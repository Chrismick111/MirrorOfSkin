"""On-demand, body-only playback of one indexed source clip from the local game."""
import json,threading,hashlib,re
from pathlib import Path
from functools import lru_cache
from coin_actions import (check,index,options,source_options,references,extensions,PRIMARY_CUTS,
                          effective_model_pair,resource_override_root)
import performance_scene as ps
from performance_http import cache_root
from sprite_gallery import thumb_dir,thumb_path

_lock=threading.Lock()

def coin_faces():
    # Only the two ordinary coin faces from this Workbench's configured game.
    game=ps.resource_catalog.resolve_roots().get('game_dir')
    if not game:raise ValueError('未找到游戏目录')
    root=Path(game)/'LimbusCompany_Data'
    files=tuple(root/n for n in ('resources.assets','sharedassets1.assets','resources.assets.resS'))
    return _faces(files,tuple((s.st_size,s.st_mtime_ns) for s in map(Path.stat,files)))

@lru_cache(1)
def _faces(files,stamp):
    import base64,io
    reader=ps.unity()
    ps.resource_catalog._ensure_unity_config(reader)
    def sprite(asset,name):
        for obj in asset.objects.values():
            if obj.type.name=='Sprite' and obj.peek_name()==name:return obj.read()
        raise ValueError('游戏中未找到普通硬币图标')
    with files[0].open('rb') as fa,files[1].open('rb') as fb:
        a,b=reader.load(fa).file,reader.load(fb).file
        pair=[sprite(a,'BattleUI_NewCoin_0'),sprite(b,'BattleUI_NewCoin_1')]
        front,back=(s.m_RD.texture for s in pair)
        check(front.m_FileID==0 and 0<back.m_FileID<=len(b.externals)
              and b.externals[back.m_FileID-1].path=='resources.assets'
              and front.m_PathID==back.m_PathID)
        obj=a.objects[front.m_PathID]
        check(obj.type.name=='Texture2D')
        tex=obj.read()
        stream=tex.m_StreamData
        check(tex.m_Name=='BattleUI_NewCoin' and 0<tex.m_Width<=4096 and 0<tex.m_Height<=4096
              and stream.path==files[2].name and 0<stream.size<=16*1024*1024
              and 0<=stream.offset<=stamp[2][0]-stream.size)
        with files[2].open('rb') as data:
            data.seek(stream.offset)
            tex.image_data=data.read(stream.size)
            check(len(tex.image_data)==stream.size)
        atlas=tex.image
        result={}
        for key,s in zip(('front','back'),pair):
            r=s.m_Rect
            x,y,w,h=map(int,(r.x,r.y,r.width,r.height))
            check(0<w==h<=512 and 0<=x<=atlas.width-w and 0<=y<=atlas.height-h)
            out=io.BytesIO()
            atlas.crop((x,atlas.height-y-h,x+w,atlas.height-y)).save(out,'PNG')
            result[key]='data:image/png;base64,'+base64.b64encode(out.getvalue()).decode('ascii')
        check(result['front']!=result['back'])
        return result

# Reuse only the current, small, self-contained model for neighbouring coins.
# The one-shot expiry never polls the game, filesystem or UI.
_recent=None
_expiry=None
def _forget(expected=None):
    global _recent,_expiry
    if expected is not None and expected is not _expiry:return
    if _expiry:_expiry.cancel()
    _recent=_expiry=None

def _expire():
    with _lock:_forget(threading.current_thread())

def _scene(asset,stamp,model,dependencies,linked,detail,reader,scripts):
    global _recent,_expiry
    rel,size,mtime,digest=stamp
    path=asset/rel
    key=(asset,stamp,model)
    reusable=not dependencies and not linked and size<=72*1024*1024
    if reusable and _recent and key==_recent[0]:return _recent[1:]
    _forget()
    who=model.removeprefix('story_')
    # Keep the prefab and its serialized external references in the same reader.
    # A cached scene must not hold the launcher's file open between requests.
    env=reader.load(path.read_bytes() if reusable else str(path),*(str(asset/k) for k,_ in dependencies))
    if dependencies:
        required={cab for _,cab in dependencies}
        files={o.assets_file.name:o.assets_file for o in env.objects}
        externals={e.name for cab,f in files.items() if cab not in required for e in f.externals}
        check(required<=externals and required<=files.keys(),'外部动作文件身份不匹配')
    if linked:
        from coin_linked import read_profile
        extracted={'variants':[read_profile(ps.native_timeline_extract,env,scripts,who,linked,detail)]}
    else:
        extracted=ps.native_timeline_extract.extract(str(path),who,scripts,env,None)
    st=path.stat()
    check((st.st_size,st.st_mtime_ns)==(size,mtime) and fingerprint(path)==digest,
          '读取期间本地动作文件发生变化，请重试')
    if reusable:
        _expiry=threading.Timer(12,_expire)
        _expiry.daemon=True
        _expiry.start()
        _recent=(key,env,extracted)
    return env,extracted

def _mos_family_state(family):
    """True: this family is in the MOS package; False: definitely not; None: cannot tell."""
    import zipfile
    from coin_install import NAME,deployed,retired
    files=list(deployed().glob(NAME+'_*.carra2'))
    if not files:
        prior=retired()
        if prior:files=[prior]
    if not files:return False
    if len(files)!=1:return None
    p=files[0]
    try:
        if p.resolve()!=p:return None
        with zipfile.ZipFile(p) as z:
            return any(item.startswith(family+'/') for item in z.namelist())
    except (OSError,zipfile.BadZipFile):
        return None

def _mos_family(family):
    """A foreign mod's active appearance must remain visible in the editor."""
    return _mos_family_state(family) is True

# Generated from complete, separately parsed catalogs. Only identical internal
# prefab paths in the same bundle family are eligible. Never take the newest directory.
_PERSONA_REVISIONS = {
    '10104_YiSang_SpicebushFlowerAppearance': ('2db4b2b3d700381ac964fe5fb4310cf4', '0d2f7d04322f6a1316ff18f51029f458', '74c3d392e271e2b989847a04b8633140'),
    '10106_Yisang_WCorpAppearance': ('c34a22dd105d6f265524d1b75f28c590', 'acfa41e743484279089337047e5fb1b8', 'f0358e068ce5c0e395060fcdecd3591f'),
    '10109_Yisang_RingFingerAppearance': ('430bf5eb51acb7b68526380dcdac0708', 'bc971e11b70ff1b6c121a33bf847355e', '3195b1d444c0fd2a4458da50ccc0c438'),
    '10112_Yisang_LiuAppearance': ('e6ea42f887c7d8de771cd8879bdebd60', '8c03fb2b90c205c2c491b34c2f0f65fd', 'e63446b77a6b14cfef3c8a7f1e3a722c'),
    '10113_YiSang_DerSchutzeAppearance': ('ea4df2a967bacb22ed60d851d6b933fa', '33d8cd1bf3e7bd31f585f1601c9f7f6d', '8b4afa8e5bbb8b8cabc3f8407829a1cc'),
    '10114_Yisang_Heishou_WuAppearance': ('542073e7a35cf28f05bc85f4dbf6a099', '25b8926773d867eb7bfd316923d758c7', '7097e2c2236e71ec27fc69fa8d018628'),
    '10115_YiSang_Index_FatherAppearance': ('56fa6a86fb5194e55948325f410fea8c', 'a1eb67b8fb386b43f7a09e1639bb611f', '3f187b554fb13ec9003785286e7f88d6'),
    '10116_Yisang_LostPassangerAppearance': ('e6e6e20ddbc9027d2fc5c02861830613', 'd5d3a28842dfcb20dde15f06dcfa108b', '1f52bb8c1d4d4df679221127d8311fb9'),
    '10204_Faust_CromerAppearance': ('15ad918cdd13669dca148334ecca4686', '1b2ac1f61604949d5d5e471558afb9f2', '02ec33c6a845ad145b7c5b6c48739715'),
    '10206_Faust_SevenAppearance': ('a2637e20c43c34ba623d452b675bff27', '3ed0bd8e0a0559c598ef5b1262234ecd', '5d181ff533b88564bd65a5cee49736c1'),
    '10207_Faust_ForsakenMurderer_LOBAppearance': ('e0398eb4a35ae7c93c29f96cf8a37d6d', 'bb7736273b88637d9094ea042b320607', 'aaa8266bca69ccf3e43d2bafa2c517c2'),
    '10208_Faust_SwordGroupAppearance': ('d2d7b443cf00317c62319da5c266c737', '5bee8a7c30b48cc213c8b0f888cde732', 'd9a0e9bb81018469be8b3a610c392a15'),
    '10211_Faust_FireMothAppearance': ('9e25fb89b7a4f7287323a13a97bcc9d0', '4edb369137dc0ddf75a2f8d5bf8a1848', '087aeee61c15dc984ce1e60774cb3df3'),
    '10213_Faust_Shi_EastAppearance': ('98cd8552ee2884c88e17762724979062', 'cc1c6a3e3c45c43464760882addbd809', '26e5157c42c453f9bb730c1406ed2a28'),
    '10214_Faust_IndexFinger_ProselyteAppearance': ('7cd19f91be61d16f47fe70786baa7c56', '4e4ce14252b6064d08ec1ea92c024c70', 'dfcbfbb0de61352b743d8a12d44e349d'),
    '10216_Faust_YunaAppearance': ('302b370f7163ba12f0255b8463a8b78c', 'cab938bec64d81aede33ad3c778fa469', '019fc06f3dc7f894d1525a91845aab20'),
    '10305_Donquixote_CinqAppearance': ('327af15329afb2ca81b6de96e8c0db91', '7fe0898bcc767437d930f3ea58252995', 'f655eafa0519deff17ee83154962a8fa'),
    '10306_Donquixote_MiddleFingerAppearance': ('cf961c90a478b28d385caa3aa3088748', '5dbafbf37e1b11f3861ceb557205cf18', 'f03ee158701c7ca8726c98762493e4be'),
    '10309_Donquixote_TCorpAppearance': ('d24625f3007c6b85f02025030d244418', '3c2ea6f0ae099abb1dfbb0b86b002e7a', '84a2dd2f4ad046c5ae44f4b02f15b4bb'),
    '10311_Donquixote_Cinq_EastAppearance': ('9cb1eb0b0ad447c72168185624e05936', '784fa008c4296cc96cdf9aa51a47e17c', '862dd214713e5779e7c6198e2f089939'),
    '10312_Donquixote_HatredAppearance': ('e6b081766c20bd8f57b6c07e172c0e5c', '8be1f8ef026b0dbc4e4a40a660f44c6b', '0cc958d17d6e9898ae11bf32ff497624'),
    '10314_Donquixote_Index_DiscipleAppearance': ('4c3cc603588063c796d9dc13b598511d', '4fcf165e3d6a6a9c493ee4f569203c75', '6e30b1eb614737919ac415e11f4c4861'),
    '10314_Donquixote_Index_Disciple_AwakenAppearance': ('4c3cc603588063c796d9dc13b598511d', '4fcf165e3d6a6a9c493ee4f569203c75', '6e30b1eb614737919ac415e11f4c4861'),
    '10315_Donquixote_LeNoir_CaptainAppearance': ('a5ea16604ab6baf0071278f2ed5adbfd', '9c63a04adc6d1ba64a97aaaea90e15a5', '5525911015a6c418be213c6f5842311b'),
    '10316_Donquixote_WedgeAppearance': ('ac41703fafe9f5910caf6b062f2c5234', '0213bc4c2d65437ffcd92dd8d1a30acf', '68615822ca45068b205fd77ee6a0124c'),
    '10405_Ryoshu_WCorpAppearance': ('e875a2a712a614646052a1c0c742620c', '2593768d4001ab3334b347091605c351', '784585efca91070c5880d11605d86d31'),
    '10408_Ryoshu_NellyAppearance': ('be479aa6254a64dbc78e02a89ea4bc81', 'bce2dbc1a30a388bae52592ae0f055f9', 'c5b949d0af9a85f28c541253c4032708'),
    '10413_Ryoshu_LindaiyuAppearance': ('434cfafc5b1cc84f6c9ef2978c7a8e96', '75b36ac62c9b08f9bf6bc4872c3d6362', 'bb1e461a866f1ed51a018c6a9e6598d4'),
    '10414_Ryoshu_AriuneAppearance': ('dc8a18674de826362dcd02a6fa1c2b10', '315dd7b2a18ccfb9259563ded5f80736', '732ddaea30ff8802c59c5f8f4fdad904'),
    '10415_Ryoshu_Pinky_FatherAppearance': ('8df1ab6948f49560fb5242170636ebc5', '49833202afaae87db001f66a9d43b01a', '1ec2b1065a2dd3beb9ef1748a21d7d39'),
    '10416_Ryoshu_LeNoirAppearance': ('91cfc591c332f748c603c7f929bd9406', '590f7121dc3d06a22b757218b51e267d', 'cb6a003a631ba396901357a1b5b5d893'),
    '10506_Meursault_RCorpAppearance': ('3e91a8ac65e2da7a0ddd588f4e65e6a5', 'eb4e0b12d9d6a3cd74e3a4cef8160c7e', '7595626a64f76745a6ab0355426ef48b'),
    '10510_Meursault_DieciAppearance': ('8565404b8975020d7d4b8f7711e6f2b9', '2fa191d2fb5c9d5f09873ad442747b44', '7b4bd16f45d216da7ad78bb01a46486d'),
    '10512_Meursault_LeiHengAppearance': ('7c27469e3044a45077a55c54bf396212', '111979c6a829fb417843e98c9e82360d', 'c6be430e9fc57b3d0904219cc00ff845'),
    '10514_Meursault_HornetAppearance': ('f1a67ab3f56ddbbc9b3ebfa3cb8a0d13', '3afad9966cd050056789ce33dc8dc0c3', 'ad7822f0a83460e5a33bdf912a3a6e76'),
    '10515_Meursault_RingFinger_Fauvism_BearAppearance': ('076cb6141d6fcd79358817a77dbd0974', '1d392bfaebdd435533202dc44ee78457', '6c9f020d38a27ea028b319b8b7e07c50'),
    '10516_Meursault_Heishou_Si_EliteAppearance': ('7014a9ea230c7c41cf1308752668d9b5', 'd41408fb0f557e366966576142589710', 'b78612e71487551e142da12d1c2de253'),
    '10608_Honglu_Dieci_Appearance': ('b59df3e603dd7d6266c82239a7daac7c', '0f43313ae41dfcc83d2b238a8bf8ec9c', 'd2da5067eac3e7d3a0c10e4f1404fdfc'),
    '10611_Honglu_FullStopAppearance': ('52cdb00e2eb95e24cbc4ae74ceaa3ec6', 'a6e526ae09167462557d8ff25da77901', '59cabe133a5ca02c51db358efa4e06dc'),
    '10612_Honglu_RCorpAppearance': ('f74ad9a9a75113a4fbfaa15fe438af90', '9b0fdba7895f262af60a8ce4f84a4564', '92e10caff79799769ea0bb8c50f38a6f'),
    '10613_Honglu_JiaqiuAppearance': ('c5a88905e63b22a743f0dd9d36c2e75d', '1baa5fbde6fbe1ae5ab35eb16554d12c', '6974d70f55a2d6f1e5d35ddfe11b1d7e'),
    '10614_Honglu_RingFinger_FatherAppearance': ('f87793797587a593e184126430002ea1', '498500584dbc071a7834e5b60f18c620', '248322222180e29f13e7c12dc4c164d1'),
    '10616_Honglu_Cinq_EastAppearance': ('a369852da2bafb471ddfe1699078616f', '6bd1e1c07c87ac1f61472eb189faafa1', 'f528752b624ebc626c43f9d39d91f58d'),
    '10617_Honglu_3F_FloorManagerAppearance': ('2e86431d2428a5cec9fac0d3d2e261cf', '714f3c5be9076b5cf37c83ee9be30a88', '4b3317f507ad038b79fdeaa538d6c0cb'),
    '10704_Heathclif_NCorpAppearance': ('15ad918cdd13669dca148334ecca4686', '1b2ac1f61604949d5d5e471558afb9f2', '02ec33c6a845ad145b7c5b6c48739715'),
    '10708_Heathcliff_OufiAppearance': ('d6ca764084fcfb171765cd282a51dd16', 'b209db520857550a0826e132801c7c08', '4f234ba4067e003d11b66bcb67dd1fe8'),
    '10711_Heathcliff_TamakiAppearance': ('de7047e0c66a86e2f6bf38c9115b7ba7', '365929c75b5dfc10206bedc63f601fa9', 'b678246dc43e654894559e45d90fd715'),
    '10712_Heathclif_KurokumoAppearance': ('09e2e7883f69a0ac4286428054e1cd90', 'd3b6e9c2819730ea24cb77f41f2b4710', '15c55af8ba9311c8520abfc6118471ca'),
    '10715_Heathcliff_MiddleFinger_RicardoAppearance': ('f7395b64abefabbd5af4bbb06ba1ad1e', '8c4f1bab6e8dd7960912fa5a96ce40d3', 'e328780cf44d768922a67947fe71aae8'),
    '10717_Heathcliff_Needle_KingAppearance': ('65fc77cef02d986d4d72e3a6eec5a8f9', 'dc8950d0ef5de3e93a0dda31d921cdf7', 'e34d3e00f5ad2e354a5dead2a8e6bef0'),
    '10808_Ishmael_AhabAppearance': ('5f6b588d93675218d7adc6eb34474417', 'ac8182a727cbb21732380586b5f07767', 'f864be1b715c6be72c79eebc13a225d5'),
    '10811_Ishmael_kurokumoAppearance': ('a5df63839f58ce44ac3ee441dec5e0b3', '0dc00e9f377b0fb7b21f1ac03fce7c30', 'b348ecf86a19edff88e3e89acbe71510'),
    '10814_Ishmael_MiddleFinger_DiscipleAppearacne': ('42d2116eb66018ec744b86e38f761ede', '0eff242d3c24c9bd33e0aa5650592da7', 'c41be6ee1844d0f66175e309c357c8ed'),
    '10815_Ishmael_LCD_AengduAppearance': ('6804b4b059cbb95349d9380824cc0447', '1355aad3b3231469919543a832c35683', '1355aad3b3231469919543a832c35683'),
    '10816_Ishmael_LeRouge_HighdomesticAppearance': ('8457ee31f461fd827d023707d90a3b0f', '2b6a8ed2835340ecea5b49ce07f73019', '957d78d84d61ada5d54777d1122a9660'),
    '10905_Rodion_EliteFixerAppearance': ('1e64c6359f1ac2fa4650e5367dca112f', 'f2e872e26c5efaf978a26d82668e8788', '8590c4fc3e15342e35ed6c99971caaab'),
    '10907_Rodion_DieciAppearance': ('1b77079d9fe5e5a66f7b28976b3e13e1', '4fa8eb659fc95bfc5fa1208284d72f17', '4b025026719d8949515622a3d433937a'),
    '10908_Rodion_LiuAppearance': ('cc3c384225b19be637f44f718140de7a', 'c2751f18ab8a39d1ada929e824ba73b0', '15a2a7ddfe3a956e7e8f8551ff0c0ad2'),
    '10911_Rodion_DulcineaAppearance': ('1a326914526208e5a5a6592dfb37e172', '39644df73f6d970c1f85869175bff585', '8234257685c35b5de1031afed32549bb'),
    '10912_Rodion_Heishou_SiAppearance': ('917a518bc129ff577d11edb59bfdfda5', 'a6b355a17e0ceaccb52350d96ab9c242', '1aebd73890bc5f0b56e81b41b939266e'),
    '10914_Rodion_RCorpAppearance': ('d2ba2f94ece14e7ddd83ceb7d5664685', 'fe734bda12585eaa53daf159b0c89496', 'd179012fc6f036fd721ad4dea724d300'),
    '10916_Rodion_Thumb_FatherAppearance': ('977b949a63c3203388cc1143c4c226ab', '48e9a0cd912ad92a6fa82390fbf4dcd1', '272def915b97e59677d3ae4de6a81b79'),
    '10917_Rodion_ScissorsAppearance': ('7a1078d78aa0ff8cf7d286e67a20c842', '4ea112e9026ccd440d3b7470a0e3b507', '6193922e2ce958dd99896a47c23641aa'),
    '11008_Sinclair_CinqAppearance': ('cf420cc9175bf08a9997679c5b2a81bd', '44a27d2dd29c92ef8a777284bb1c9c38', '3f1f4452b18a144654b6cf7f1139e59d'),
    '11009_Sinclair_PhilipAppearance': ('8a58254572d83d9e21a8458bba0b166f', 'd860cd2eacac0d283b8330ececb1cb29', '16937fc73f3d692892eb73654eb70ca5'),
    '11009_Sinclair_Philip_AwakenAppearance': ('8a58254572d83d9e21a8458bba0b166f', 'd860cd2eacac0d283b8330ececb1cb29', '16937fc73f3d692892eb73654eb70ca5'),
    '11011_Sinclair_DevyatAppearance': ('408129f3ead0b6a8d12be8dcaa539f73', 'ef2e126acdec4b318c44f1167a32bce9', 'ae20570484350f5b8f476ec99c021735'),
    '11012_Sinclair_MiddleAppearance': ('084ed187b6c837463d2af362b8b6bfce', '4fcacd498288f79b8d0edd37a4d2c802', '370f71e5cb21bb7db6fb6beefbdc857a'),
    '11013_Sinclair_Thumb_SoldatoAppearance': ('5deb2bd5f6e54a66979c0c73da92d5a1', '212870d7666a01ce617da21a8738983d', '669ab742220062055d44dae160aba052'),
    '11015_Sinclair_PinkyFinger_DiscipleAppearance': ('180325819a1d965e9974b248ebc106fe', '3176b7baacd717854bc85a810bf01116', '757c1e8d255af6d25bb86104b2cfdbb9'),
    '11016_Sinclair_BuffetAppearance': ('7191c41e66e73770717fcfaa6b0a01fe', '2eac3d1e9c2d221c78f17101379c4507', 'f2ca658dcb4d1520a65257441f80672c'),
    '11016_Sinclair_Buffet_PerfectAppearance': ('7191c41e66e73770717fcfaa6b0a01fe', '2eac3d1e9c2d221c78f17101379c4507', 'f2ca658dcb4d1520a65257441f80672c'),
    '11017_Sinclair_WedgeAppearance': ('d2baf4050640a0fbc8de81c3637b468c', '9b62776ea64842e12c152b1a4fe80a20', '9b62776ea64842e12c152b1a4fe80a20'),
    '11018_Sinclair_NightDrifterAppearance': ('b61432f19be5d5f4d0b5e1cb7c24a73b', '4096ba1bbf65a4ae1a2f12ea129a6a79', 'b9384d231a7df1916688a05fc699beb7'),
    '11105_Outis_OlgaAppearance': ('0f9c88ebb22bc2ff5410bd2e7fbc52bd', 'e1fc97cb87af5a1c14cc234794c4de89', '9130f742733a8f5bdf067aa2d84dd731'),
    '11107_Outis_DerFreischutzAppearance': ('9c1258939a7398ed60c30b073e87fe39', '145541186dc7b8af779c4eef3c44be98', '94cc64ffab3ad6c578ffab02356210ed'),
    '11108_Outis_JosephineAppearance': ('41912209543ae5c32aa36dba4ac7bce7', 'a6d3cec5b581aced62d1333a9a6c9f86', 'ca36fc44bd8dfefe0bbbdc7f6214b235'),
    '11110_Outis_WCorpAppearance': ('ad8dbc34c058d9408c139e4c275a0772', '8f0416bf14e78dcf619a02c1369bbfb6', '5c009d8f4c87c6f708fbae5e65857d2f'),
    '11111_Outis_BarberAppearance': ('d42743c2b0d91403169eba5a1331e6b3', '928729cece5a363a83812f17b3261b6b', 'e4b715c6904c9d250b4e01a5ebce7a11'),
    '11112_Outis_BlackHand_MaoAppearance': ('ebfd59afd7b437d0e1f3b12745ee55e5', '63983e63b5c1f6e38b31919701d6f542', 'c128c892e351b0a9d93893244141e813'),
    '11114_Outis_LCAAppearance': ('c29d865fa1eb4f87faad30740b191eb5', 'abd2ee1ca5b333eea2cd6ff6ce85d9b3', 'd6ff383a2e9a75c32bcc71ed069c4fe9'),
    '11115_Outis_Middle_FatherAppearance': ('e006e495fc2a4de2c3593dd63d4e7bb5', '40e29ffb98c53326e5ca6ca1bd339fdd', '0b0561490e736f120efcfa2410dea1a7'),
    '11116_Outis_Wedge_OscarAppearance': ('5eba2016d563975f190015dc1bab2ec7', 'b56ea63b8ed27fe9caaa9d81106897e7', '7c04bf947a5797556881a65f849c853c'),
    '11207_Gregor_SmeeAppearance': ('22e1648902016465a122cc6b68b69991', '5d2faa9aed8a14a276ae268e0c55f978', '7b694cca1b2cb0f2a8dd5d4cf86b8245'),
    '11209_Gregor_LintonAppearance': ('09943c47226c3978e49ac371b60dc10c', 'ff75980c1d87d8ef6759b3e329047a25', '662ee3f12934e3bb5b9dae5779770094'),
    '11210_Gregor_PriestAppearance': ('dbdfedfe2eced1e4ffda63fdab4c41d4', '1afa4ed566f61bf1f8d38cfa613f5f9e', '530f02bd4a32da3957a8cc5a8fd6b5ef'),
    '11211_Gregor_FirePunchAppearance': ('0c6d20a0e7a641cd511e6440b4b2389c', 'de61835d920cdd1599f83d33fe02a457', 'eaa990c3f222dcf9c467581ec5963bb9'),
    '11212_Gregor_Heishou_SiAppearance': ('f60d53f5b26bf63fc65f333a80236fc4', '6cdcbf28969aeb9b94c71ebdeda53451', '7e69f29698589592d5a62cef0527f735'),
    '11213_Gregor_AllenAppearance': ('d85ed5cfa36152dd86bfd3ad1747c31f', 'adbfa5b8fe44888af4452ccfc9488be0', 'ea5e2ae3db670f97f2f58aba634cee2b'),
    '11214_Gregor_BigBird_LampAppearance': ('4cc6cceee15004b1296ec9462d86c5fe', 'd86688c25784e87a659bf01580ecff80', '434f79a44aae92f68b66195666ce33dd'),
    '11215_Gregor_ElectricCentipedeAppearacne': ('b8f6a5cd32297f24f84a2d2b3438e80f', '871703de9ed2aa80207027f2fa96eeea', '8d932aebdfc34b5c091458edf0ac4b0c'),
    '11216_Gregor_SalvadorAppearance': ('640a74651c0ab352b6517589a6a68b2f', 'f11a557fe4bc737f1f57b75773612ba1', 'f11a557fe4bc737f1f57b75773612ba1'),
    '11217_Gregor_B2FloorManagerAppearance': ('802428c86f67eda6c6cbd8565dfd4dfa', '84ad68646129b7a1a399f610f988a4a8', '2676e25f7609de839a40384af390599e'),
}
_CATALOG_SHA256 = ('9ef9b9141898f7cf22053c86221219b09532149d1bf6b590f61a558a9cf26020', '4925d81357c94464bc0989af943459c0a0075bba28312ac1ef05d56ecdcca461')

# Exact SD prefab bindings verified independently in both updated catalogs.
_CURRENT_CATALOG = ('b986da41ae0dd24ff902caaa3f38461ce22042fb19e51bee388809fde14c0acc',)*2
_CURRENT_PAIRS = {
    '10104_YiSang_SpicebushFlowerAppearance': ('2db4b2b3d700381ac964fe5fb4310cf4', '74c3d392e271e2b989847a04b8633140'),
    '10106_Yisang_WCorpAppearance': ('c34a22dd105d6f265524d1b75f28c590', 'f0358e068ce5c0e395060fcdecd3591f'),
    '10109_Yisang_RingFingerAppearance': ('430bf5eb51acb7b68526380dcdac0708', '3195b1d444c0fd2a4458da50ccc0c438'),
    '10112_Yisang_LiuAppearance': ('e6ea42f887c7d8de771cd8879bdebd60', 'e63446b77a6b14cfef3c8a7f1e3a722c'),
    '10113_YiSang_DerSchutzeAppearance': ('ea4df2a967bacb22ed60d851d6b933fa', '8b4afa8e5bbb8b8cabc3f8407829a1cc'),
    '10114_Yisang_Heishou_WuAppearance': ('542073e7a35cf28f05bc85f4dbf6a099', '7097e2c2236e71ec27fc69fa8d018628'),
    '10115_YiSang_Index_FatherAppearance': ('56fa6a86fb5194e55948325f410fea8c', '3f187b554fb13ec9003785286e7f88d6'),
    '10116_Yisang_LostPassangerAppearance': ('e6e6e20ddbc9027d2fc5c02861830613', '1f52bb8c1d4d4df679221127d8311fb9'),
    '10204_Faust_CromerAppearance': ('15ad918cdd13669dca148334ecca4686', '02ec33c6a845ad145b7c5b6c48739715'),
    '10206_Faust_SevenAppearance': ('a2637e20c43c34ba623d452b675bff27', '5d181ff533b88564bd65a5cee49736c1'),
    '10207_Faust_ForsakenMurderer_LOBAppearance': ('e0398eb4a35ae7c93c29f96cf8a37d6d', 'aaa8266bca69ccf3e43d2bafa2c517c2'),
    '10208_Faust_SwordGroupAppearance': ('d2d7b443cf00317c62319da5c266c737', 'd9a0e9bb81018469be8b3a610c392a15'),
    '10211_Faust_FireMothAppearance': ('9e25fb89b7a4f7287323a13a97bcc9d0', '087aeee61c15dc984ce1e60774cb3df3'),
    '10213_Faust_Shi_EastAppearance': ('98cd8552ee2884c88e17762724979062', '26e5157c42c453f9bb730c1406ed2a28'),
    '10214_Faust_IndexFinger_ProselyteAppearance': ('7cd19f91be61d16f47fe70786baa7c56', 'dfcbfbb0de61352b743d8a12d44e349d'),
    '10216_Faust_YunaAppearance': ('302b370f7163ba12f0255b8463a8b78c', '019fc06f3dc7f894d1525a91845aab20'),
    '10305_Donquixote_CinqAppearance': ('327af15329afb2ca81b6de96e8c0db91', 'f655eafa0519deff17ee83154962a8fa'),
    '10306_Donquixote_MiddleFingerAppearance': ('cf961c90a478b28d385caa3aa3088748', 'f03ee158701c7ca8726c98762493e4be'),
    '10309_Donquixote_TCorpAppearance': ('d24625f3007c6b85f02025030d244418', '84a2dd2f4ad046c5ae44f4b02f15b4bb'),
    '10311_Donquixote_Cinq_EastAppearance': ('9cb1eb0b0ad447c72168185624e05936', '862dd214713e5779e7c6198e2f089939'),
    '10312_Donquixote_HatredAppearance': ('e6b081766c20bd8f57b6c07e172c0e5c', '0cc958d17d6e9898ae11bf32ff497624'),
    '10314_Donquixote_Index_DiscipleAppearance': ('4c3cc603588063c796d9dc13b598511d', '6e30b1eb614737919ac415e11f4c4861'),
    '10314_Donquixote_Index_Disciple_AwakenAppearance': ('4c3cc603588063c796d9dc13b598511d', '6e30b1eb614737919ac415e11f4c4861'),
    '10315_Donquixote_LeNoir_CaptainAppearance': ('a5ea16604ab6baf0071278f2ed5adbfd', '5525911015a6c418be213c6f5842311b'),
    '10316_Donquixote_WedgeAppearance': ('ac41703fafe9f5910caf6b062f2c5234', '68615822ca45068b205fd77ee6a0124c'),
    '10405_Ryoshu_WCorpAppearance': ('e875a2a712a614646052a1c0c742620c', '784585efca91070c5880d11605d86d31'),
    '10408_Ryoshu_NellyAppearance': ('be479aa6254a64dbc78e02a89ea4bc81', 'c5b949d0af9a85f28c541253c4032708'),
    '10413_Ryoshu_LindaiyuAppearance': ('434cfafc5b1cc84f6c9ef2978c7a8e96', 'bb1e461a866f1ed51a018c6a9e6598d4'),
    '10414_Ryoshu_AriuneAppearance': ('dc8a18674de826362dcd02a6fa1c2b10', '732ddaea30ff8802c59c5f8f4fdad904'),
    '10415_Ryoshu_Pinky_FatherAppearance': ('8df1ab6948f49560fb5242170636ebc5', '1ec2b1065a2dd3beb9ef1748a21d7d39'),
    '10416_Ryoshu_LeNoirAppearance': ('91cfc591c332f748c603c7f929bd9406', 'cb6a003a631ba396901357a1b5b5d893'),
    '10506_Meursault_RCorpAppearance': ('3e91a8ac65e2da7a0ddd588f4e65e6a5', '7595626a64f76745a6ab0355426ef48b'),
    '10510_Meursault_DieciAppearance': ('8565404b8975020d7d4b8f7711e6f2b9', '7b4bd16f45d216da7ad78bb01a46486d'),
    '10512_Meursault_LeiHengAppearance': ('7c27469e3044a45077a55c54bf396212', 'c6be430e9fc57b3d0904219cc00ff845'),
    '10514_Meursault_HornetAppearance': ('f1a67ab3f56ddbbc9b3ebfa3cb8a0d13', 'ad7822f0a83460e5a33bdf912a3a6e76'),
    '10515_Meursault_RingFinger_Fauvism_BearAppearance': ('076cb6141d6fcd79358817a77dbd0974', '6c9f020d38a27ea028b319b8b7e07c50'),
    '10516_Meursault_Heishou_Si_EliteAppearance': ('7014a9ea230c7c41cf1308752668d9b5', 'b78612e71487551e142da12d1c2de253'),
    '10608_Honglu_Dieci_Appearance': ('b59df3e603dd7d6266c82239a7daac7c', 'd2da5067eac3e7d3a0c10e4f1404fdfc'),
    '10611_Honglu_FullStopAppearance': ('52cdb00e2eb95e24cbc4ae74ceaa3ec6', '59cabe133a5ca02c51db358efa4e06dc'),
    '10612_Honglu_RCorpAppearance': ('f74ad9a9a75113a4fbfaa15fe438af90', '92e10caff79799769ea0bb8c50f38a6f'),
    '10613_Honglu_JiaqiuAppearance': ('c5a88905e63b22a743f0dd9d36c2e75d', '6974d70f55a2d6f1e5d35ddfe11b1d7e'),
    '10614_Honglu_RingFinger_FatherAppearance': ('f87793797587a593e184126430002ea1', '248322222180e29f13e7c12dc4c164d1'),
    '10616_Honglu_Cinq_EastAppearance': ('a369852da2bafb471ddfe1699078616f', 'f528752b624ebc626c43f9d39d91f58d'),
    '10617_Honglu_3F_FloorManagerAppearance': ('2e86431d2428a5cec9fac0d3d2e261cf', '4b3317f507ad038b79fdeaa538d6c0cb'),
    '10704_Heathclif_NCorpAppearance': ('15ad918cdd13669dca148334ecca4686', '02ec33c6a845ad145b7c5b6c48739715'),
    '10708_Heathcliff_OufiAppearance': ('d6ca764084fcfb171765cd282a51dd16', '4f234ba4067e003d11b66bcb67dd1fe8'),
    '10711_Heathcliff_TamakiAppearance': ('de7047e0c66a86e2f6bf38c9115b7ba7', 'b678246dc43e654894559e45d90fd715'),
    '10712_Heathclif_KurokumoAppearance': ('09e2e7883f69a0ac4286428054e1cd90', '15c55af8ba9311c8520abfc6118471ca'),
    '10715_Heathcliff_MiddleFinger_RicardoAppearance': ('f7395b64abefabbd5af4bbb06ba1ad1e', 'e328780cf44d768922a67947fe71aae8'),
    '10717_Heathcliff_Needle_KingAppearance': ('65fc77cef02d986d4d72e3a6eec5a8f9', 'e34d3e00f5ad2e354a5dead2a8e6bef0'),
    '10808_Ishmael_AhabAppearance': ('5f6b588d93675218d7adc6eb34474417', 'f864be1b715c6be72c79eebc13a225d5'),
    '10811_Ishmael_kurokumoAppearance': ('a5df63839f58ce44ac3ee441dec5e0b3', 'b348ecf86a19edff88e3e89acbe71510'),
    '10814_Ishmael_MiddleFinger_DiscipleAppearacne': ('42d2116eb66018ec744b86e38f761ede', 'c41be6ee1844d0f66175e309c357c8ed'),
    '10815_Ishmael_LCD_AengduAppearance': ('6804b4b059cbb95349d9380824cc0447', '1355aad3b3231469919543a832c35683'),
    '10816_Ishmael_LeRouge_HighdomesticAppearance': ('8457ee31f461fd827d023707d90a3b0f', '957d78d84d61ada5d54777d1122a9660'),
    '10905_Rodion_EliteFixerAppearance': ('1e64c6359f1ac2fa4650e5367dca112f', '8590c4fc3e15342e35ed6c99971caaab'),
    '10907_Rodion_DieciAppearance': ('1b77079d9fe5e5a66f7b28976b3e13e1', '4b025026719d8949515622a3d433937a'),
    '10908_Rodion_LiuAppearance': ('cc3c384225b19be637f44f718140de7a', '15a2a7ddfe3a956e7e8f8551ff0c0ad2'),
    '10911_Rodion_DulcineaAppearance': ('1a326914526208e5a5a6592dfb37e172', '8234257685c35b5de1031afed32549bb'),
    '10912_Rodion_Heishou_SiAppearance': ('917a518bc129ff577d11edb59bfdfda5', '1aebd73890bc5f0b56e81b41b939266e'),
    '10914_Rodion_RCorpAppearance': ('d2ba2f94ece14e7ddd83ceb7d5664685', 'd179012fc6f036fd721ad4dea724d300'),
    '10916_Rodion_Thumb_FatherAppearance': ('977b949a63c3203388cc1143c4c226ab', '272def915b97e59677d3ae4de6a81b79'),
    '10917_Rodion_ScissorsAppearance': ('7a1078d78aa0ff8cf7d286e67a20c842', '6193922e2ce958dd99896a47c23641aa'),
    '11008_Sinclair_CinqAppearance': ('cf420cc9175bf08a9997679c5b2a81bd', '3f1f4452b18a144654b6cf7f1139e59d'),
    '11009_Sinclair_PhilipAppearance': ('8a58254572d83d9e21a8458bba0b166f', '16937fc73f3d692892eb73654eb70ca5'),
    '11009_Sinclair_Philip_AwakenAppearance': ('8a58254572d83d9e21a8458bba0b166f', '16937fc73f3d692892eb73654eb70ca5'),
    '11011_Sinclair_DevyatAppearance': ('408129f3ead0b6a8d12be8dcaa539f73', 'ae20570484350f5b8f476ec99c021735'),
    '11012_Sinclair_MiddleAppearance': ('084ed187b6c837463d2af362b8b6bfce', '370f71e5cb21bb7db6fb6beefbdc857a'),
    '11013_Sinclair_Thumb_SoldatoAppearance': ('5deb2bd5f6e54a66979c0c73da92d5a1', '669ab742220062055d44dae160aba052'),
    '11015_Sinclair_PinkyFinger_DiscipleAppearance': ('180325819a1d965e9974b248ebc106fe', '757c1e8d255af6d25bb86104b2cfdbb9'),
    '11016_Sinclair_BuffetAppearance': ('7191c41e66e73770717fcfaa6b0a01fe', 'f2ca658dcb4d1520a65257441f80672c'),
    '11016_Sinclair_Buffet_PerfectAppearance': ('7191c41e66e73770717fcfaa6b0a01fe', 'f2ca658dcb4d1520a65257441f80672c'),
    '11017_Sinclair_WedgeAppearance': ('d2baf4050640a0fbc8de81c3637b468c', '9b62776ea64842e12c152b1a4fe80a20'),
    '11018_Sinclair_NightDrifterAppearance': ('b61432f19be5d5f4d0b5e1cb7c24a73b', 'b9384d231a7df1916688a05fc699beb7'),
    '11105_Outis_OlgaAppearance': ('0f9c88ebb22bc2ff5410bd2e7fbc52bd', '9130f742733a8f5bdf067aa2d84dd731'),
    '11107_Outis_DerFreischutzAppearance': ('9c1258939a7398ed60c30b073e87fe39', '94cc64ffab3ad6c578ffab02356210ed'),
    '11108_Outis_JosephineAppearance': ('41912209543ae5c32aa36dba4ac7bce7', 'ca36fc44bd8dfefe0bbbdc7f6214b235'),
    '11110_Outis_WCorpAppearance': ('ad8dbc34c058d9408c139e4c275a0772', '5c009d8f4c87c6f708fbae5e65857d2f'),
    '11111_Outis_BarberAppearance': ('d42743c2b0d91403169eba5a1331e6b3', 'e4b715c6904c9d250b4e01a5ebce7a11'),
    '11112_Outis_BlackHand_MaoAppearance': ('ebfd59afd7b437d0e1f3b12745ee55e5', 'c128c892e351b0a9d93893244141e813'),
    '11114_Outis_LCAAppearance': ('c29d865fa1eb4f87faad30740b191eb5', 'd6ff383a2e9a75c32bcc71ed069c4fe9'),
    '11115_Outis_Middle_FatherAppearance': ('e006e495fc2a4de2c3593dd63d4e7bb5', '0b0561490e736f120efcfa2410dea1a7'),
    '11116_Outis_Wedge_OscarAppearance': ('5eba2016d563975f190015dc1bab2ec7', '7c04bf947a5797556881a65f849c853c'),
    '11207_Gregor_SmeeAppearance': ('22e1648902016465a122cc6b68b69991', '7b694cca1b2cb0f2a8dd5d4cf86b8245'),
    '11209_Gregor_LintonAppearance': ('09943c47226c3978e49ac371b60dc10c', '662ee3f12934e3bb5b9dae5779770094'),
    '11210_Gregor_PriestAppearance': ('dbdfedfe2eced1e4ffda63fdab4c41d4', '530f02bd4a32da3957a8cc5a8fd6b5ef'),
    '11211_Gregor_FirePunchAppearance': ('0c6d20a0e7a641cd511e6440b4b2389c', 'eaa990c3f222dcf9c467581ec5963bb9'),
    '11212_Gregor_Heishou_SiAppearance': ('f60d53f5b26bf63fc65f333a80236fc4', '7e69f29698589592d5a62cef0527f735'),
    '11213_Gregor_AllenAppearance': ('d85ed5cfa36152dd86bfd3ad1747c31f', 'ea5e2ae3db670f97f2f58aba634cee2b'),
    '11214_Gregor_BigBird_LampAppearance': ('4cc6cceee15004b1296ec9462d86c5fe', '434f79a44aae92f68b66195666ce33dd'),
    '11215_Gregor_ElectricCentipedeAppearacne': ('b8f6a5cd32297f24f84a2d2b3438e80f', '8d932aebdfc34b5c091458edf0ac4b0c'),
    '11216_Gregor_SalvadorAppearance': ('640a74651c0ab352b6517589a6a68b2f', 'f11a557fe4bc737f1f57b75773612ba1'),
    '11217_Gregor_B2FloorManagerAppearance': ('802428c86f67eda6c6cbd8565dfd4dfa', '2676e25f7609de839a40384af390599e'),
}

def _catalog_ids(game):
    if not game:return ()
    import catalog_index
    paths=catalog_index.catalog_paths(Path(game))
    if len(paths)!=2 or paths[1].name!='catalog_S1.bin':return ()
    try:
        result=[]
        for p in paths:
            st=p.stat()
            if not 0<st.st_size<=16777216:return ()
            # A game update can preserve file times. Check bytes on each lookup.
            result.append(hashlib.sha256(p.read_bytes()).hexdigest())
        return tuple(result)
    except OSError:return ()

def _persona_ref(name,ref,asset,game):
    override=effective_model_pair(name)
    if override:
        path=asset.joinpath(*override,'__data')
        if path.is_file():return override
    revisions=_PERSONA_REVISIONS.get(name)
    if not revisions:return ref
    family,base,download=revisions
    if ref is not None and ref!=[family,base]:return ref
    signature=_catalog_ids(game)
    if signature==_CURRENT_CATALOG:
        current=_CURRENT_PAIRS.get(name)
        check(current and current[0]==family,'当前动作目录与角色不匹配')
        import catalog_index
        path=asset/family/current[1]/'__data'
        check(path.is_file() and path.resolve()==path and catalog_index.complete_bundle_header(path),'当前版本动作资源缺失或不完整')
        check([d for d in path.parent.parent.iterdir() if d.is_dir()]==[path.parent],'有多个缓存版本，无法确定使用哪个片段')
        return list(current)
    first=asset/family/base/'__data'
    second=asset/family/download/'__data'
    if first.is_file() and ref:
        check(not second.is_file(),'当前外观同时存在安装版与下载版，请先确认游戏所用的资源')
        return ref
    if not second.is_file() or signature!=_CATALOG_SHA256:return ref
    import catalog_index
    check(second.resolve()==second and catalog_index.complete_bundle_header(second),'下载版动作资源不完整')
    check([d for d in second.parent.parent.iterdir() if d.is_dir()]==[second.parent],
          '有多个缓存版本，无法确定使用哪个片段')
    return [family,download]

def candidates(model):
    root=ps.resource_catalog.resolve_roots()
    override_root=resource_override_root()
    if override_root:
        root=dict(root,resource_root=Path(override_root).resolve())
    asset=root.get('resource_root')
    check(asset,'找不到游戏本地素材目录')
    name=model.removeprefix('story_')
    groups=json.loads((Path(__file__).parent/'data/coin_families.json').read_bytes()).get(name,[])
    ref=json.loads((Path(__file__).parent/'data/coin_bundles.json').read_bytes()).get(name)
    asset=Path(asset).resolve()
    if model.startswith('story_'):
        import coin_transfer
        info=coin_transfer.builtins_map().get(model)
        if info and (not ref or not asset.joinpath(*ref,'__data').is_file()):
            ref=info[:2]
    ref=_persona_ref(name,ref,asset,root.get('game_dir'))
    preferred=asset.joinpath(*ref,'__data') if ref else None
    matched=bool(preferred and preferred.is_file())
    if matched:paths=[preferred.relative_to(asset).as_posix()]
    else:
        paths=[f.relative_to(asset).as_posix()for group in groups for f in (asset/group).glob('*/__data') if f.is_file()]
        check(len(paths)<=1,'有多个缓存版本，无法确定使用哪个片段')
    check(paths,'本机索引未找到此外观，请核对本地动作资源')
    result=[]
    asset=Path(asset).resolve()
    for rel in paths:
        f=(asset/rel).resolve()
        # The visual loader keeps the stock file beside its active override.
        # Never sample an already-edited coin as the original action.
        original=f.with_name('__original')
        if original.is_file():
            owner=_mos_family_state(rel.split('/')[0])
            # An unreadable/duplicated MOS package must not fall back to the active
            # file: it may already be an edited coin.
            check(owner is not None,'无法确认原动作备份归属，请先在浮士德中核对已投放的逐币文件')
        if original.is_file() and owner:
            check(original.resolve()==original and f==asset/rel,'原动作备份路径异常')
            f=original
            rel=f.relative_to(asset).as_posix()
        check(asset in f.parents and f.is_file())
        st=f.stat()
        result.append((rel,st.st_size,st.st_mtime_ns,fingerprint(f)))
    return asset,tuple(result),matched

def inactive_body_tracks(motion,body,who):
    """Yield isolated *reference* tracks. Never mutate the serialized clip or enable a live track."""
    if body.get('name')!=who or body.get('type')!='Animator' or body.get('actorLayerPath') is None:return
    if not body.get('cab') or not body.get('path_id') or len(motion['parts'])!=1:return
    piece=motion['parts'][0]
    tracks=piece.get('tracks',[])
    groups=[t for t in tracks if len(t.get('track_path',[]))==1 and
            (t.get('script')or{}).get('class')=='GroupTrack' and not t.get('muted')
            and re.fullmatch(r'[0-9]+',t.get('name') or '')]
    if not groups or len(groups)>16 or len({t['name']for t in groups})!=len(groups):return
    if len({tuple(t['track_path'])for t in tracks})!=len(tracks):return
    animations=[t for t in tracks if (t.get('script')or{}).get('class')=='AnimationTrack']
    # Only an entirely inactive animation section qualifies. No guessing on mixed content.
    if any(t.get('muted')!=1 for t in animations):return
    for group in groups:
        candidates=[]
        for track in animations:
            if track['track_path'][:-1]!=group['track_path'] or not track.get('clips'):continue
            b=track.get('binding') or {}
            if b.get('actor') is not True or any(b.get(k)!=body[k] for k in ('name','type','cab','path_id')):continue
            # The reader is given an isolated in-memory copy, no sound, markers, helpers or events.
            copy=dict(track,muted=0,markers=[])
            isolated=dict(piece,tracks=[dict(group,markers=[]),copy])
            candidates.append(dict(motion,parts=[isolated]))
        if 0<len(candidates)<=8:yield group['name'],candidates

@lru_cache(8)
def decode(asset,paths,model,detail,part,expected,folder,dependencies=(),linked=None,actor=None,animator=None):
    who=model.removeprefix('story_')
    reader=ps.unity()
    ps.resource_catalog._ensure_unity_config(reader)
    scripts=ps.script_types.shared(asset)
    found=[]
    for stamp in paths:
        rel=stamp[0]
        env,extracted=_scene(asset,stamp,model,dependencies,linked,detail,reader,scripts)
        for owner in extracted['variants']:
            if animator:
                check(not any(t['detail']==detail and t['parts'] for t in owner['motions']),'动作组已变化，请重新核对')
                found.append((rel,env,None,owner.get('body_binding') or {}))
                continue
            for motion in owner['motions']:
                if motion['detail']!=detail:continue
                parts=[p for p in motion['parts'] if p['index']==part and p.get('name')==expected]
                if len(parts)!=1:continue
                if linked and actor is not None:
                    check(parts[0]['actor_path']==[actor[0]] and owner['body_binding']['actorLayerPath']==actor[1],
                          '联动人物轨道或身体层与核对版本不符')
                found.append((rel,env,dict(motion,parts=parts),owner.get('body_binding') or {}))
    check(len(found)==1,'无法唯一核对所选片段，未播放其他动作')
    rel,env,motion,body=found[0]
    bundles={rel:{(o.assets_file.name,str(o.path_id)):o for o in env.objects}}
    if animator:
        from coin_controller import resolve
        clip,label=resolve(model,detail,body,bundles[rel])
        check((clip.assets_file.name,str(clip.path_id),body['actorLayerPath'])==animator and label==expected,
              '动画控制器状态已变化')
        sample=ps._body_clip_preview(clip,body,rel,bundles[rel],detail,label,':animator','reference')
        check(sample,'未读取到本人动作层')
        samples=[sample]
    else:samples=ps._skills(motion,rel)
    samples=list(samples)
    stills=[]
    def collect(samples,reference=False):
        takes=[]
        for skill in samples:
            piece=skill['parts'][0]
            if piece['index']!=part or piece['label']!=expected:continue
            duration=piece['duration']
            if not duration or not 0<duration<120:continue
            hits=[e['local_time'] for e in skill['events'] if e['track']=='hit' and e.get('local_time') is not None]
            skill['events']=[e for e in skill['events'] if e['track']=='action' and e['part']==part]
            ps._frames(skill,bundles,thumb_dir(folder),None)
            frames=[]
            for f in skill['frames']:
                if not f.get('thumb') or not f.get('duration'):continue
                if reference and f.get('actor') is not True:continue
                component=f.get('appearanceLayer') or {}
                is_part=component.get('role')=='part'
                unbound=(not f.get('binding') and body.get('name')==who and
                          body.get('actorLayerPath') is not None and f.get('layerPath')==body['actorLayerPath'])
                if (linked or animator or reference) and f.get('layerPath')!=body.get('actorLayerPath'):continue
                if not (f.get('actor') or is_part or unbound):continue
                if not (f['duration']>0 and 0<=f['time']<duration):continue
                frames.append({k:f[k] for k in ('time','duration','thumb','layer','size','pivot','pixelsPerUnit','rendererScale') if k in f})
                frames[-1].update(order=component.get('order',0),path=str(f.get('layerPath')))
            # A single authenticated actor pose can occupy the whole retained
            # replay window. Never duplicate it to imitate continuous motion.
            if not reference and not linked and not animator and len(frames)==len(skill['frames'])==1:
                from coin_actions import REROLLS
                profile=REROLLS.get(model.split('_',1)[0],{})
                frame=skill['frames'][0]
                if (model==profile.get('model') and len(paths)==1 and paths[0][3]==profile['digest']
                        and any(row['tracks'][2][:2]==[str(detail)+'/'+str(part),expected] for row in profile['groups'].values())
                        and frame.get('actor') is True and frame.get('layerPath')==body.get('actorLayerPath')
                        and frame['time']==0 and abs(frame['duration']-duration)<1e-5):
                    stills.append(dict(id=skill['id'],group=piece.get('timeGroup'),duration=duration,frames=frames,hits=hits,still=True))
            if not any(len({f['thumb'] for f in frames if f['path']==path})>=2 for path in {f['path'] for f in frames}):continue
            if len({f['thumb'] for f in frames})<2:continue
            if any(t['frames']==frames for t in takes):continue
            takes.append(dict(id=skill['id'],group=piece.get('timeGroup'),duration=duration,frames=frames,hits=[] if reference else hits))
        return takes
    takes=collect(samples)
    inactive=False
    if not takes and len(stills)==1 and len(samples)==1:takes=stills
    if not takes and not linked and not animator:
        for group,tracks in inactive_body_tracks(motion,body,who):
            usable=[]
            for track in tracks:
                usable.extend(collect(ps._skills(track,rel),True))
            if len(usable)==1:
                segment=usable[0]
                if not any(x['frames']==segment['frames']for x in takes):
                    takes.append(dict(segment,group=group))
                    inactive=True
    check(takes,'这个片段没有可播放的连续角色原帧，已保留原适配')
    return dict(timeline=expected,takes=takes,inactiveReference=inactive)

def dependencies_for(model,slot,asset,paths,verified=False):
    row=references()['models'].get(model,{})
    if row and not verified:
        from coin_actions import marker_attacks,REROLLS,branch_group,FINISHERS
        split=FINISHERS.get(model)
        if split and slot in split['legacy']:
            check(len(paths)==1 and paths[0][3]==row['sha']==split['digest'],'收尾动作资源已变化，请重新核对')
        for owner,profile in REROLLS.items():
            if model==profile['model'] and branch_group(owner,1,slot):
                check(len(paths)==1 and paths[0][3]==row['sha']==profile['digest'],'条件重投动作资源已变化，请核对游戏版本')
        if any(slot in clips for p,skills in marker_attacks().items() if index()['phases'][p][0][0]==model
               for _,clips,_ in skills.values()):
            check(len(paths)==1 and paths[0][0] in ('/'.join(row['pair']+[leaf]) for leaf in ('__data','__original'))
                  and paths[0][3]==row['sha'],'该硬币的旧式动作资源已变化，请核对当前游戏版本')
    links=row.get('links',{}).get(slot)
    if not links:return ()
    check(len(paths)==1 and paths[0][0] in ('/'.join(row['pair']+[leaf]) for leaf in ('__data','__original')),'原动作文件版本已变化，无法核对关联资源')
    result=[]
    for record in (links if verified else [row,*links]):
        pair=record['pair']
        check(len(pair)==2 and all(re.fullmatch('[0-9a-f]{32}',key) for key in pair))
        path=asset.joinpath(*pair,'__data').resolve() if record is not row else asset/paths[0][0]
        check(asset in path.parents and path.is_file(),'关联动作资源缺失')
        check(fingerprint(path)==record['sha'],'关联动作资源版本不符')
        if record is not row:result.append((path.relative_to(asset).as_posix(),record['cab']))
    return tuple(result)

def reference_source(body):
    person=body['identity'];stage=body['stage'];slot=body['slot'];skill=body['reference']
    check(all(type(v)is str for v in (person,slot,skill)) and type(stage)is int)
    data=references()
    ref=data['skills'].get(skill)
    check(ref and ref['identity']==person and ref['stage']==stage,'原技能与形态不匹配')
    matches=[x['timeline'] for x in ref['clips'] if x['slot']==slot]
    check(len(matches)==1,'本招未收录这个片段')
    model=ref['model']
    expected=data['models'][model]
    pair=expected['pair']
    check(len(pair)==2 and all(re.fullmatch('[0-9a-f]{32}',key) for key in pair))
    root=ps.resource_catalog.resolve_roots().get('resource_root')
    check(root,'找不到游戏本地素材目录')
    asset=Path(root).resolve()
    path=asset.joinpath(*pair,'__data').resolve()
    check(asset in path.parents and path.is_file(),'本地片段已移除，请重新核对资源')
    st=path.stat()
    check(fingerprint(path)==expected['sha'],'本招资源与核对版本不符，未播放')
    paths=((path.relative_to(asset).as_posix(),st.st_size,st.st_mtime_ns,expected['sha']),)
    return model,asset,paths,expected['catalog'],matches[0]

def fingerprint(path):
    result=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):result.update(chunk)
    return result.hexdigest()

def handle(store,body):
    check(type(body)is dict and body.get('op')=='demo')
    keys={'op','identity','stage','slot'}
    check(set(body) in (keys,keys|{'reference'},keys|{'borrowFor'},keys|{'followOwner'}))
    ident=body['identity'];stage=body['stage'];slot=body['slot']
    if not _lock.acquire(False):raise ValueError('另一个动作正在读取，请稍后再试')
    try:
        import coin_transfer
        if 'followOwner' in body:
            check(ident in ('10412','10613') and body['followOwner']==ident and type(stage)is int
                  and 1<=stage<=len(index()['phases'][ident]) and type(slot)is str and slot in source_options(ident,stage))
            return coin_transfer.preview(store,ident,slot,source_options(ident,stage)[slot][0],
                                         model=index()['phases'][ident][stage-1][0])
        if 'borrowFor' in body:
            target=body['borrowFor']
            phases=index()['phases']
            check(type(target)is list and len(target)==2 and type(target[0])is str and target[0] in phases
                  and type(target[1])is int and 1<=target[1]<=len(phases[target[0]]) and type(ident)is str
                  and type(stage)is int and type(slot)is str and [ident,stage]!=target)
            if not coin_transfer.external(ident):
                check(ident in phases and 1<=stage<=len(phases[ident]) and slot in source_options(ident,stage))
                owner,n=target
                model=phases[ident][stage-1][0]
                if phases[ident][stage-1]!=phases[owner][n-1]:
                    return coin_transfer.preview(store,ident,slot,source_options(ident,stage)[slot][0],model=model)
        if coin_transfer.external(ident):
            check(type(stage)is int and stage==1 and coin_transfer.valid(slot) and 'reference' not in body)
            return coin_transfer.preview(store,ident,slot)
        if (type(ident)is str and ident.startswith('story_') and ident in index()['phases']
                and type(stage)is int and stage==1 and 'reference' not in body and type(slot)is str
                and coin_transfer.valid(slot) and slot in options(ident,stage)
                and ident in coin_transfer.builtins_map() and index()['phases'][ident][0][0]==ident):
            try:
                sample=coin_transfer.preview(store,ident,slot,options(ident,stage)[slot][0])
                if sample:return sample
            except (ValueError,KeyError,IndexError):pass
        if 'reference' not in body:
            check(type(ident)is str and type(stage)is int and type(slot)is str)
            extra=extensions().get((ident,stage,slot))
            if extra:body=dict(body,reference=extra[0])
        if 'reference' in body:
            model,asset,paths,matched,expected=reference_source(body)
        else:
            check(type(ident)is str and ident in index()['phases'])
            phases=index()['phases'][ident]
            check(type(stage)is int and 1<=stage<=len(phases) and type(slot)is str)
            opts=options(ident,stage)
            check(slot in opts,'当前形态没有这个动作片段')
            model=phases[stage-1][0]
            asset,paths,matched=candidates(model)
            expected=opts[slot][0]
            profile=PRIMARY_CUTS.get(model)
            if profile and slot in profile['slots']:
                check(len(paths)==1 and paths[0][3]==profile['digest'],'普通形态资源已变化，请重新核对')
        detail,part=map(int,slot.split('/'))
        dependencies=dependencies_for(model,slot,asset,paths,'reference' in body)
        linked=ident if 'reference' in body and references()['skills'][body['reference']].get('linked') else None
        actor=tuple(references()['skills'][body['reference']]['actor'][slot]) if linked else None
        animator=tuple(references()['skills'][body['reference']].get('animator',())) if 'reference' in body else None
        for attempt in range(2):
            result=decode(asset,paths,model,detail,part,expected,cache_root(store),dependencies,linked,actor,animator)
            names={f['thumb'] for take in result['takes'] for f in take['frames']}
            if all(thumb_path(cache_root(store),name) is not None for name in names):
                return dict(result,catalogMatch=matched,linked=True) if linked else dict(result,catalogMatch=matched)
            # Evict stale descriptors only. Never remove a user's image or switch clips.
            decode.cache_clear()
            _forget()
        raise ValueError('部分动作原帧无法读取')
    finally:_lock.release()
