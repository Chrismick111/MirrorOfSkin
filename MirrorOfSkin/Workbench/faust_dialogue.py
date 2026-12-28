"""Open FaustLauncher's own translation window with only this appearance's text."""
from pathlib import Path
from functools import lru_cache
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

from file_lock import FileLock
from framepack_dialogue import (LOOK, BUNDLE_NAME, MAX_MANIFEST, read_manifest, plain_file,
                                _safe_name, _plain_directory, DIRECTORY)
from appearance_dialogue import _battle_line, _framepack_owner, _event_owner
from voice_binding import bubble_lines, revision_files, bank_matches, signal_runtime
from import_packages import read_index, read_library, _marked_package
from mos_data import imported_config_shape

PAGE = '_internal/web/custom_translation/index.html'
LAYER = 'changes_MirrorOfSkin.json'
OWNER = re.compile('[1-9][0-9]{2,7}')
EVENT = re.compile('[a-zA-Z0-9_-]{1,191}')
FOCUS = '    $("tree-search").focus();'
EXE = 'FaustLauncher.exe'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def existing(path, limit=16777216):
    if not os.path.lexists(path):
        return None
    require(plain_file(path) and path.resolve() == path.absolute() and path.stat().st_size <= limit,
            '文件不可用或体积超限 · ' + path.name)
    return path.read_bytes()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2).encode('utf8')


def write(path, raw):
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(raw)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def documents(lang, owner):
    require(OWNER.fullmatch(owner), '没有可确认的台词归属')
    folder = lang / 'LLC_zh-CN'
    require(_plain_directory(folder), '未找到浮士德的 LLC_zh-CN 汉化资源，请先更新汉化')
    result = {}
    # Some speakers have a separate form file. Never fold equal event
    # IDs across files: the launcher patches (relative path, ID) pairs.
    shared={k:info['file'] for k,info in _SHARED_LINES.items() if _event_owner(k)==owner}
    ambiguous=misplaced_events(lang,shared)
    voices = [path for path in (folder / 'PersonalityVoiceDlg').glob('Voice_*_' + owner + '*.json')
              if re.fullmatch(owner + '[A-Za-z]?', path.stem.rsplit('_',1)[-1])]
    for path in sorted(voices) + sorted(folder.glob('BattleSpeechBubbleDlg*.json')):
        rows = {}
        for item in json.loads(existing(path)).get('dataList', []):
            if not isinstance(item, dict):
                continue
            event = item.get('id')
            if not isinstance(event, str) or not EVENT.fullmatch(event) or not isinstance(item.get('dlg'), str):
                continue
            if path.parent==folder and event in shared and (event in ambiguous or shared[event]!=path.name):
                continue
            if _event_owner(event) != owner:
                continue
            require(event not in rows, '台词 ID 重复，无法确定归属 · ' + event)
            prefix=shared_caption(path.relative_to(lang).as_posix(),event)
            rows[event] = dict(id=event, desc=(prefix+' · ' if prefix else '')+str(item.get('desc') or event), dlg=item['dlg'])
        if rows:
            result[path.relative_to(lang).as_posix()] = rows
    return result


def owned_model(root, addon, look):
    require(LOOK.fullmatch(look), '无效的模组外观')
    identity = 'story_' + look
    index = read_index(root)
    package = next((p for p in index['packages'] if identity in p['identities']), None)
    require(package and identity not in package.get('missing_identities', []) and
            index['library'] == read_library(addon), '请先恢复该外观模型或核对外观库归属')
    loc = root/'Assets/ImportedSkins'/(look + '.loc')
    parts = (existing(loc, 4096) or b'').decode().split('/')
    require(len(parts) == 3 and parts[0] == DIRECTORY and _safe_name(parts[1]) and
            BUNDLE_NAME.fullmatch(parts[2]), '该外观尚无独立模型目录')
    folder = addon / DIRECTORY / parts[1]
    require(_plain_directory(addon / DIRECTORY) and _plain_directory(folder) and
            folder.resolve() == folder and plain_file(folder / parts[2]), '缺少对应的外观资源')
    cfg = (existing(loc.with_suffix('.cfg'), 1024*1024) or b'').decode('ascii').splitlines()
    require(package['directory'] == parts[1] and _marked_package(folder,package['id'])
            and imported_config_shape(cfg) and cfg[3]==parts[2],
            '外观包、模型与台词目录不一致，请先恢复外观')
    return folder / (look + '.voice.tsv'), (index['library'], package['id'], parts[2])


def voice_binding(root, look):
    """Keep the exact verified selection in the editor snapshot, including split banks."""
    lib = root/'Assets/ImportedVoices'
    links = set()
    for item in (existing(lib/'bindings.tsv') or b'').decode('ascii').splitlines():
        if not item.startswith(look + '\t'):
            continue
        _, speaker, rev, bank = item.split('\t')
        require(OWNER.fullmatch(speaker) and re.fullmatch('[a-f0-9]{64}', rev)
                and _safe_name(bank), '语音包映射无效')
        folder = lib / rev
        if folder.resolve() == folder and bank_matches(folder/bank, revision_files(folder)):
            links.add((speaker, rev, bank))
    require(len({item[:2] for item in links}) <= 1, '该外观关联多个语音来源，无法唯一定位')
    return tuple(sorted(links))


def binding_matches(links, policy):
    if not links or policy is None:
        return True
    from voice_binding import validate_voice_policy
    policy = validate_voice_policy(policy)
    return any(speaker == policy['owner'] and bank.casefold() == policy['bank'].casefold()
               for speaker, _, bank in links)


def bank_references(root, rows, owner, links):
    """The bank supplies fallback text. Only a personal edit belongs in the sidecar."""
    if not links or links[0][0] != owner:
        return
    linked = root/'Assets/ImportedVoices'/links[0][1]
    for (_, key), line in bubble_lines(linked, {owner}, revision_files(linked)).items():
        key = key.lower()
        if _framepack_owner(key) == owner and (key not in rows or not rows[key]['dlg']):
            rows[key] = dict(id=key, desc='当前语音包 · '+key, dlg=line, reference_only=True)


# Only suggest fallback text. No model, voice binding or caption is written on open.
_MOD_TEMPLATES = (
    ('battleentry', '进入战斗'), ('battle_select', '战斗中选中人格'),
    ('battle_endcommand', '进行攻击'), ('battle_enemy_break', '敌方混乱'),
    ('battle_break', '自身混乱'), ('battle_kill', '击杀敌方'),
    ('battle_allydead', '友方阵亡'), ('battle_dead', '自身阵亡'),
    ('battle_clear', '战斗胜利'), ('battle_clear_ex', 'EX 战斗胜利'),
    ('battle_defeat', '战斗失败'),
)

def add_mod_templates(rows, owner):
    # A skill without a variant number supplies a fallback to caption lookups only.
    # Numbered lines and audio keep their existing precedence.
    entries = [(prefix+'_'+owner+'_1', hint) for prefix,hint in _MOD_TEMPLATES]
    entries.extend(('battle_s'+str(slot)+'_'+owner, f'技能 {slot} · 无专属台词时使用')
                   for slot in (1,2,3))
    for key,hint in entries:
        row = rows.setdefault(key,dict(id=key,desc=key,dlg=''))
        if row['desc']==key:
            row['desc']='自定义模板 · '+hint+' · 触发取决于外观支持'


def mod_document(root, addon, lang, entry):
    look = entry['appearance_name']
    require(entry['identity_id'] == 'story_' + look, '外观归属不一致')
    target, model = owned_model(root, addon, look)
    prior = existing(target, MAX_MANIFEST)
    original = read_manifest(target) if prior is not None else []
    links = voice_binding(root, look)
    require(binding_matches(links, entry.get('imported_voice')), '语音包绑定正在切换，请刷新工作台后重试')
    owner = (original[0][0] if original else links[0][0] if links else
             str((entry.get('private_declaration') or {}).get('personality', '')))
    require(OWNER.fullmatch(owner), '作者未声明说话人，也没有独立台词或已绑定语音。请导入带人物声明或台词的完整模组。')
    rows, wav = {}, {}
    for _, key, audio, text in original:
        rows[key] = dict(id=key, desc=key, dlg=text)
        wav[key] = audio
    if _plain_directory(lang / 'LLC_zh-CN'):
        for source in documents(lang, owner).values():
            for key, item in source.items():
                key = key.lower()
                if _framepack_owner(key) == owner:
                    rows.setdefault(key, dict(id=key, desc=item['desc'], dlg=''))
    # Stock coverage can be partial. Only offer missing keys on this imported look.
    add_mod_templates(rows, owner)
    return target, prior, {'外观战斗语音与气泡.json': rows}, (owner, original, wav, model, links)


def layer_values(patch, docs):
    result = {}
    require(isinstance(patch, dict), '汉化修改记录格式无效')
    for name in docs.keys() & patch.keys():
        changes = patch[name].get('dataList', [])
        require(isinstance(changes, list), '该文件使用位置补丁，不能按人物安全合并')
        for item in changes:
            require(isinstance(item, dict) and 'id' in item and isinstance(item.get('changes'), dict),
                    '修改记录缺少事件 ID')
            key = item['id']
            if key in docs[name] and 'dlg' in item['changes']:
                value = item['changes']['dlg']
                require(isinstance(value, str) and (name,key) not in result, '重复或非文本台词')
                result[name,key] = value
    return result


def author_references(entry, docs, owner):
    """Prefill the editor but never install a detected subtitle on open or reset."""
    private = entry.get('private_declaration') or {}
    refs = entry.get('dialogue_references')
    if private.get('personality') != owner or not isinstance(refs, dict):
        return
    rows, = docs.values()
    for key, text in refs.items():
        if (not isinstance(key, str) or key != key.casefold() or _framepack_owner(key) != owner
                or not text or not isinstance(text, str) or _battle_line(text) != text):
            continue
        row = rows.get(key)
        if row and row['dlg']:
            continue
        rows[key] = dict(id=key, desc='作者参考 · '+key, dlg=text, reference_only=True)


def published_default(row):
    return '' if row.get('reference_only') else row['dlg']


def matching_paths(patch, docs):
    """FaustLauncher resolves the suffix in each pack, including our LLC_zh-CN."""
    require(isinstance(patch, dict), '汉化修改记录格式无效')
    names = {name.split('/', 1)[1].casefold():name for name in docs}
    for raw in patch:
        parts = [s for s in raw.replace('\\', '/').split('/') if s]
        if len(parts) < 2:
            continue
        # Match without opening any patch-supplied path. Windows collapses . and ..
        suffix = []
        for s in parts[1:]:
            if s == '..':
                if not suffix:
                    raise ValueError('汉化记录包含跨语言目录路径，请在浮士德中修正')
                suffix.pop()
            elif s != '.':
                suffix.append(s.rstrip(' .'))
        name = names.get('/'.join(suffix).casefold())
        if name:
            yield raw, name


def stock_layer(patch, docs, own=False):
    seen, values = set(), {}
    for raw, name in matching_paths(patch, docs):
        if own:
            require(raw == name, 'MirrorOfSkin 记录含其他语言目录或同名路径，请先在浮士德中统一该文件路径')
        entry = patch[raw]
        if isinstance(entry, list) and not own:
            entry = {'dataList':entry}
        require(isinstance(entry, dict), '台词文件修改记录无效')
        rows = entry.get('dataList', [])
        require(isinstance(rows, list), '该文件使用位置补丁，不能按人物安全合并')
        for item in rows:
            require(isinstance(item, dict) and isinstance(item.get('id'), str)
                    and isinstance(item.get('changes'), dict), '台词修改缺少事件 ID 或使用位置补丁')
            key = item['id']
            if key not in docs[name]:
                continue
            require((raw,key) not in seen and 'id' not in item['changes'], '台词事件 ID 重复或被修改')
            seen.add((raw,key))
        values.update(layer_values({name:entry}, docs))
    return values


def stock_texts(lang, docs, patch):
    layers = json.loads(existing(lang/'changes_layers.json') or b'{}')
    require(isinstance(layers, dict), '浮士德汉化层设置格式无效')
    def disabled(marker):
        state = layers.get(marker)
        return isinstance(state,dict) and state.get('disabled',False)
    paths = sorted(lang.glob('*.json'), key=lambda p:(p.name.lower()!='changes.json',p.name.lower()))
    conflicts = {}
    for path in paths:
        match = re.fullmatch(r'changes(_[^/\\]+)?\.json', path.name, re.IGNORECASE)
        if not match or path.name.lower() == 'changes_layers.json':
            continue
        marker = (match[1] or '')[1:]
        if path.name.lower() == LAYER.lower():
            require(not disabled(marker), '请先在浮士德自定义汉化中启用 MirrorOfSkin 修改记录')
            continue
        if not disabled(marker):
            conflicts.update(stock_layer(json.loads(existing(path)), docs))
    require(not disabled('MirrorOfSkin'), '请先在浮士德自定义汉化中启用 MirrorOfSkin 修改记录')
    current = stock_layer(patch, docs, own=True)
    for (name,key), value in conflicts.items():
        if (name,key) in current:
            # merge_stock edits only IDs visible in docs. Preserve both original layers.
            del current[name,key]
            del docs[name][key]
            if not docs[name]:
                del docs[name]
        else:
            docs[name][key]['dlg'] = value
    require(docs, '全部台词存在汉化层冲突，请先在浮士德中处理')
    return current, conflicts



# Source data generated from stock appearance aliases, event memberships and locale paths.
_STORY_INDEX = {'contracts': {'story_10215_Faust_Ring_Disciple_CastOffAppearance': ['137dfeac092bbaa56895974face07fd38f57f6d9e3f470f994cea5dc135dd9cb',
                                                                     4,
                                                                     11,
                                                                     {'battle_s2_10215_1_1': [8],
                                                                      'battle_s3_10215_1_1': [9],
                                                                      'battle_special_10215_2': [10]}],
               'story_10314_Donquixote_Index_Disciple_AwakenAppearance': ['a8a0ef7c8c503b927bcc8a2ec9d253dce86e393331dc65c6fb417cc1eca33ffa',
                                                                          4,
                                                                          12,
                                                                          {'battle_s3_10314_1_4': [9]}],
               'story_10401_Ryoshu_Base_CP9Appearance': ['efd1b55d8f87caaed4f29fa45cca372bda6c019e5d74ef81d49417da2be85612',
                                                         3,
                                                         6,
                                                         {}],
               'story_10701_Heathclif_Base_C6Appearance': ['6a1ccac311e6e951712fdf69acb7ef197171957e33fefda0b39ba8537910284d',
                                                           3,
                                                           5,
                                                           {}],
               'story_10710_Heathclif_WHunt_RideAppearance': ['62b5ba17351d7c6278bfe4954cfa75badd3ef9b1837d03e3c31b8353a999aa15',
                                                              5,
                                                              13,
                                                              {'battle_s2_10710_ride_1': [8],
                                                               'battle_s3_10710_large_2': [10],
                                                               'battle_s3_10710_large_3': [10],
                                                               'battle_s3_10710_ride_4': [9]}],
               'story_1079': ['d43dee9b369a4b901e7de1a5cfd1a201b7016e7a6b7496f141b43e5659e75d7f',
                              11,
                              37,
                              {'7SV-050-05': [37],
                               '7SV-BV-014-1_4': [10],
                               '7SV-BV-014-1_5': [10],
                               '7SV-BV-016': [12],
                               '7SV-BV-017': [13],
                               '7SV-BV-018-1_3': [14],
                               '7SV-BV-020-1_3': [16],
                               '7SV-BV-021_1': [24],
                               '7SV-BV-021_2': [24]}],
               'story_1082_Distorted_HohenheimAppearance': ['4654fe067ea935af5bd23706c5871b05e2b3a496b231b066012536972c397ad0',
                                                            4,
                                                            4,
                                                            {}],
               'story_10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance': ['22f1e65875e7e875e5483961d722ae5fb7013df31f96c20842e66b93406fe03e',
                                                                               6,
                                                                               17,
                                                                               {'battle_s3_10915_1_1': [9],
                                                                                'battle_s3_10915_1_5': [9],
                                                                                'battle_special_10915_1_1': [12],
                                                                                'battle_special_10915_1_2': [12],
                                                                                'battle_special_10915_1_3': [12]}],
               'story_11009_Sinclair_Philip_AwakenAppearance': ['fcc723cbd53b60ba68ae650b1dfc5f2fed73314349b93487cb0835d72168496b',
                                                                2,
                                                                5,
                                                                {'battle_s3_11009_2_1': [9]}],
               'story_11016_Sinclair_Buffet_PerfectAppearance': ['e4cab48d49b9ebe9c038cc897ed1245ddc29e8252ac8757c80f5380d8d54fc85',
                                                                 9,
                                                                 30,
                                                                 {'battle_s2_11016_2_4': [8],
                                                                  'battle_s3_11016_2_1': [9],
                                                                  'battle_s3_11016_2_1-01': [9, 13],
                                                                  'battle_s3_11016_2_2': [9],
                                                                  'battle_s3_11016_2_2-01': [13],
                                                                  'battle_s3_11016_2_3': [9],
                                                                  'battle_s3_11016_2_3-01': [13],
                                                                  'battle_special_11016_10_a': [11, 14],
                                                                  'battle_special_11016_10_b': [11, 14]}],
               'story_1135_NLONL_ContemptSpiral_JiahuanAppearance': ['f1f3a8a0cbb8e83b9b29560ca2b8f5e0ec5be75424209f146da59dea140c7ce1',
                                                                     7,
                                                                     12,
                                                                     {'8SV-037': [13]}],
               'story_1136_NLONL_DerSchutze_GuboAppearance': ['79afc73b26207701f0e8b8a2f011e80c9924cf557a6adc8f40350fde145c7cdc',
                                                              8,
                                                              18,
                                                              {}],
               'story_1137_JiaqiuAppearance': ['f7a8981f9a93fdff51feae44f4be9f21555041842e53f1c129ff35eb270d6195',
                                               11,
                                               27,
                                               {'8SV-020': [15], '8SV-023': [11, 12], '8SV-024': [14]}],
               'story_1145_Thumb_LeiHengAppearance': ['6672840f8da2242070942fd5163a8aad792042a6e69b404e1d5e36161414fc75',
                                                      6,
                                                      17,
                                                      {'8SV-027': [9], '8SV-031': [11]}],
               'story_1146_Elder_1Appearance': ['7796f550026427d6a304c93872ac42cb746e8ba12901d759b09d12c3b3a75104',
                                                6,
                                                13,
                                                {}],
               'story_1152_Elder_2Appearance': ['4bad53e326eb65eaec693aaacc09ca4692644d26e21c4c616b43a63aa81bbd40',
                                                12,
                                                20,
                                                {'8SV-051': [7],
                                                 '8SV-052': [7],
                                                 '8SV-057': [24],
                                                 '8SV-058': [26],
                                                 '8SV-061': [11]}],
               'story_1306_Thumb_DiscipleAppearance': ['ad5d80d72e4204a056bfd3f1bd6a2677f06e87ac3b013dbbd502d0c7d11b8157',
                                                       5,
                                                       14,
                                                       {'9SV-BAT7-00-01': [10], '9SV-BAT7-00-05': [10]}],
               'story_1314_Thumb_FatherAppearance': ['17fa71e295ac0d717b72b448060858749a4a07964629476c1076df484f27fd60',
                                                     7,
                                                     21,
                                                     {'9SV-BAT8-06-1': [12],
                                                      '9SV-BAT8-06-3': [12],
                                                      '9SV-BAT8-06-4-01': [12],
                                                      '9SV-BAT8-07-1': [13],
                                                      '9SV-BAT8-BR5-2-01': [11]}],
               'story_1318_Pinky_DiscipleAppearance': ['e9379c3597e43fe9669cb0b4eb1a7e4a8e7ea4b7975821f9560173929be3554b',
                                                       6,
                                                       10,
                                                       {}],
               'story_1319_RingFinger_DiscipleAppearance': ['b20e61a4928a469d41d0208435bf450d77344cc57d055546024ca8e4c4b145d5',
                                                            5,
                                                            14,
                                                            {}],
               'story_1322_Pinky_Father2pAppearance': ['e8758c1fcf2bde5175722034447c073f709cd4cf53929cf9a7f4e5e11c7a6f4a',
                                                       10,
                                                       18,
                                                       {}],
               'story_1322_Pinky_FatherAppearance': ['b141ea85ca96b9cacefdbb6fa778b44fbd6b7d2918329a39392afa32bb8a5140',
                                                     10,
                                                     18,
                                                     {'9SV-BAT14-03': [16]}],
               'story_1325_Index_Disciple_NormalAppearance': ['7fab36db155e6301a970f2070b2b500f00a49299d986b97ec51d7de7fb9dd323',
                                                              4,
                                                              11,
                                                              {}],
               'story_1325_Index_discipleAppearance': ['8bd1a0e8e24ebf983863a48f99e5bdc212720213ab4e7b501602e91726091b3d',
                                                       6,
                                                       21,
                                                       {}],
               'story_1327_MiddleFinger_fatherAppearance': ['c49c7ffc2a90abd87c1e21901698ab63b586cdcdc14fbe36c197af1b52e8f3d9',
                                                            6,
                                                            17,
                                                            {'9SV-BAT3-06_1': [12], '9SV-BAT3-BR5-1': [11]}],
               'story_1327_MiddleFinger_father_Phase4Appearance': ['c62254f78f7acbe9252a65fe8564a7b4f847f8ecbcda1b9f64b8901211ca184c',
                                                                   6,
                                                                   19,
                                                                   {'9SV-BAT3-BR7-2': [8],
                                                                    '9SV-BAT3-BR7-3': [8],
                                                                    '9SV-BAT3-BR8-4': [9, 11],
                                                                    '9SV-BAT3-BR9-1-02': [10]}],
               'story_1328_MiddleFinger_discipleAppearance': ['a27eaa93e36f9741849f41f2528bb100d973074628d60e0d56011cb6d2adccd4',
                                                              6,
                                                              21,
                                                              {'9SV-BAT13-03-01': [11]}],
               'story_1331_RingFinger_FatherAppearance': ['ba4997283a682c7df16d5308a4a60af5afb1ee4d2069836776ac0145af8a3d83',
                                                          9,
                                                          15,
                                                          {'9SV-BAT15-01': [7],
                                                           '9SV-BAT15-04-01': [10],
                                                           '9SV-BAT15-07': [14],
                                                           '9SV-BAT15-11-01': [15]}],
               'story_1336_RingFinger_Disciple_CastoffAppearance': ['de80ea3cc1d8bc6917a31f40f9d0c2285c5728c998c3248ef14eb6990d856925',
                                                                    6,
                                                                    16,
                                                                    {'9SV-BAT16-13-1': [10], '9SV-BAT16-14-1': [11]}],
               'story_1339': ['98106a670809950b73027adc5b27803540a466c90956f1724f86049eaeae6ba0',
                              9,
                              27,
                              {'9SV-BAT9-01': [7],
                               '9SV-BAT9-02': [8],
                               '9SV-BAT9-03': [9],
                               '9SV-BAT9-04': [10],
                               '9SV-BAT9-05': [11],
                               '9SV-BAT9-06': [12],
                               '9SV-BAT9-07': [13],
                               '9SV-BAT9-08': [14],
                               '9SV-BAT9-09': [15]}],
               'story_1343': ['3fdc56940f5da0988ba7575ea2b439e98075271cef31cfdf499df76055a22e23', 6, 20, {}],
               'story_1347_Index_fatherAppearance': ['fac0e563c35a9102e61e779a7d8302b36a020079ecc3604868274a680f6aacad',
                                                     10,
                                                     28,
                                                     {}],
               'story_1348_Index_father_Phase2Appearance': ['8471b4032aa45f110fecae1702b68d4d4e926629e7520f57dbd0856a87dc391b',
                                                            10,
                                                            28,
                                                            {}],
               'story_1353_Pinky_DiscipleAppearance': ['e2ba512973c8429d9898fee69610ef718f09733a21398799aebc4e06e40b37f0',
                                                       6,
                                                       10,
                                                       {}],
               'story_1354_RingFinger_DiscipleAppearance': ['4789c4f2863b6232a1357f97e0549731835188b074640620a343cb4f28543123',
                                                            5,
                                                            14,
                                                            {}],
               'story_1355_Index_DiscipleAppearance': ['f476488fc3e718620561d3b4f898df96845dd41ff5a0b64a8f00e3f072d26af0',
                                                       6,
                                                       21,
                                                       {}],
               'story_1355_Index_Disciple_NormalAppearance': ['43cdb77547b2a9bc72511757667e920a5f98161661839eb747fce4d917d39dfa',
                                                              4,
                                                              11,
                                                              {}],
               'story_1422_RingFinger_FauvismeDocent_WolfAppearance': ['81147c95bfcfad281d6d7a3c13d8fd88eb458b92a4e915df8449acc1d727e4c7',
                                                                       4,
                                                                       10,
                                                                       {}],
               'story_1423_RingFinger_FauvismeDocent_Wolf2pAppearance': ['443de9dae064cb6409eb6758c2d53103cc05aaeebf362c8bf111a6e8fc874575',
                                                                         5,
                                                                         13,
                                                                         {}],
               'story_1450_Distorted_ChoiAppearance': ['3740a71b6bc282acbb797221f1ba397b113096477adad77bb1731fffcf732986',
                                                       12,
                                                       23,
                                                       {'952SV-007': [24]}],
               'story_1450_Distorted_ChoiAppearance2p': ['97ff5b7605966b2987c916e785118c65c75e71e905ba6104dee79e5bd777b326',
                                                         12,
                                                         23,
                                                         {'952SV-001': [10], '952SV-002': [14], '952SV-007': [24]}],
               'story_1465_LaNoirContemporaryAppearance': ['9fb1dbe43e26c2dc61cd9ca7bf55f834c68b9f334c38255fd1f2eea5677dfb6a',
                                                           6,
                                                           8,
                                                           {'10SV-159': [12]}],
               'story_1466_LaRougeHighdomesticAppearance': ['7616d45745d4a152a8ff513dae1c7dee23fead950225cb3af06b5de593b7c40e',
                                                            7,
                                                            12,
                                                            {'10SV-147': [11], '10SV-147-01': [11]}],
               'story_1474_B1SabsalPuppetAppearance': ['d00cd2d7d582b2641202858b25cfb228c529e8f76b1bad047a5194173791ea78',
                                                       8,
                                                       19,
                                                       {'10SV-004': [10],
                                                        '10SV-005': [11],
                                                        '10SV-006': [12],
                                                        '10SV-007': [13],
                                                        '10SV-008_a': [14],
                                                        '10SV-009': [15]}],
               'story_1482_4F_LeNoir_Shoes_AAppearance': ['70d8a4dbfe16bbadb3a1baa0acd18512fe5b5f82bf2b1ad032b315d6d9b0dd2f',
                                                          5,
                                                          13,
                                                          {}],
               'story_1483_4F_LeNoir_Shoes_BAppearance': ['e7bf2c3c134a83ae7308305c34c3474a8fc31539e20c36933d95615c5b7a0994',
                                                          5,
                                                          15,
                                                          {'10SV-166': [9]}],
               'story_1484_Buffet_ImmatureAppearance': ['d5c3aaef4d24e49658f2270bfdd0458070ed4b5779739467cff05e7b191996bc',
                                                        12,
                                                        26,
                                                        {'10SV-024-01': [9],
                                                         '10SV-026': [11],
                                                         '10SV-029': [14],
                                                         '10SV-031': [16],
                                                         '10SV-032': [24, 37],
                                                         '10SV-034': [26]}],
               'story_1485_WarderAppearance': ['4102d00563a812e7e0785dd8961807a1c714af1473322f6fbef68f51cdb95680',
                                               5,
                                               16,
                                               {'10SV-120_B': [9], '10SV-121': [10], '10SV-123': [11]}],
               'story_1486_Warder_2pAppearance': ['5e56dffd002770fcb70f46cef18835addbea045dc6f46dda13e231e950218697',
                                                  9,
                                                  25,
                                                  {'10SV-128_A': [13],
                                                   '10SV-128_B': [13],
                                                   '10SV-128_C': [13],
                                                   '10SV-129_A': [12]}],
               'story_1487_Warder_3pAppearance': ['f75e02ec855e6b4dfe1edd24a13d3ba067d5946bcf455ef6967ccd9713003f00',
                                                  8,
                                                  22,
                                                  {'10SV-137_c': [12], '10SV-140': [13], '10SV-141': [14]}],
               'story_1488_B3_ControllerAppearance': ['528019c1189011940912f63c1f60af81ba1d836f30374daddda51e8a7149a7ac',
                                                      6,
                                                      11,
                                                      {}],
               'story_1495_3F_ScissorsAppearance': ['697873934966db076a150d753c917f7d9781a881fb64e64cea135c96612ddd61',
                                                    6,
                                                    19,
                                                    {'10SV-150-01': [9],
                                                     '10SV-150-02': [9],
                                                     '10SV-150-03': [9],
                                                     '10SV-151-02': [10],
                                                     '10SV-151-03': [10],
                                                     '10SV-151-04': [10],
                                                     '10SV-152_a-01': [11],
                                                     '10SV-152_a-02': [11],
                                                     '10SV-153_b-04': [12],
                                                     '10SV-153_b-05': [12]}],
               'story_1496_B2_Needle_KingAppearance': ['3b649e4cdd92fc383166171bf98e636b968b3e0873ce947aace0056765714b0b',
                                                       8,
                                                       15,
                                                       {'10SV-095': [13], '10SV-097': [15], '10SV-098': [16]}],
               'story_1503_BlackThreadAppearance': ['8ea8abd1955e2a048f30201c49fc99ecb9405bec089edab8dee0f613f0767035',
                                                    8,
                                                    15,
                                                    {}],
               'story_1506_5F_LeNoir_CaptainAppearance': ['4ba8df9c002038b1831f730984e888d3ef4281caab633146a838507cd1b616a9',
                                                          10,
                                                          16,
                                                          {}],
               'story_1517_Buffet_PerfectAppearance': ['7219429b7e65d401775c17182a4c01eaaea11c55892e462b429c62d325826f55',
                                                       10,
                                                       24,
                                                       {'10SV-051_1': [8],
                                                        '10SV-051_2': [8],
                                                        '10SV-052_1': [9],
                                                        '10SV-053_2': [10],
                                                        '10SV-054': [11],
                                                        '10SV-056_1': [13],
                                                        '10SV-056_2': [13],
                                                        '10SV-056_3': [13],
                                                        '10SV-057_1': [14],
                                                        '10SV-057_2': [14],
                                                        '10SV-066': [27]}],
               'story_1522_JeanneAppearance': ['868cde901c78fedb18c094252cb4584d80d45fe5a3649ef9aedae63cb9bafb56',
                                               4,
                                               9,
                                               {'10SV-073': [9]}],
               'story_1523_Jeanne2pAppearance': ['7210cc7eeaed029bb8ca614f0a3ce7a968929d6a7d271946474a85b16a3bb7d1',
                                                 2,
                                                 3,
                                                 {}],
               'story_1524_Jeanne3pAppearance': ['83cc924cef18a771fde32a3a7609b1648cb69899069764a3b6b7693c0de16eb3',
                                                 2,
                                                 4,
                                                 {'10SV-087': [8], '10SV-087-01': [8], '10SV-087-02': [8]}],
               'story_1580_SalvadorAppearance': ['3dce80b04b98a322c2044e62d8e7aaad88f720cdfaeccfb44652871fd7397bab',
                                                 6,
                                                 15,
                                                 {'85SV-014': [9], '85SV-015': [10]}],
               'story_1581_YunaAppearance': ['120cb7e12253fee478b8e3b1ef53c976fc1929ddbd647adcf264530f11722e4e',
                                             7,
                                             27,
                                             {'85SV-023': [9], '85SV-024_2': [11], '85SV-024_3': [12]}],
               'story_1582_PhilipAppearance': ['5d257fb824e4f3b9e46a9c7ca59d7f37a9285bc6f5c80f237ff57c7c8d47fb7b',
                                               2,
                                               5,
                                               {'85SV-031': [9], '85SV-036': [10]}],
               'story_1583_OscarAppearance': ['f3735bd3c86bc0644fd7bfcb36c4283154d6dc14271559918a21c5fcd28fca6a',
                                              5,
                                              11,
                                              {'85SV-046_6': [9], '85SV-048_3-01': [11], '85SV-048_6': [11]}],
               'story_1584_PamelyAppearance': ['abcfa43fc80f1679f47269cc3362562e5aa5dd1d679ffcb3c18b04cc2fb3c761',
                                               5,
                                               16,
                                               {'85SV-055': [10]}],
               'story_1585_PamelaAppearance': ['5c76042d307212401c12d36aebe60fcc884684bc7ff88888e0220fed2593879e',
                                               6,
                                               15,
                                               {'85SV-064': [10], '85SV-066': [12]}],
               'story_1587_Philip_AwakenAppearance': ['17854cd2049ad3c6c8810b140cfeb6e794fb3ec7067d0c728e0aeef7bd630780',
                                                      3,
                                                      7,
                                                      {'85SV-041': [9]}],
               'story_30501_Meursault_KimSatGatAwakenAppearance': ['c6427ccb691dac963186ca27f13a6a6160a0202072921d4f12728a53b86f17a1',
                                                                   4,
                                                                   13,
                                                                   {'battle_s3_30501_1': [9, 10],
                                                                    'battle_s3_30501_2': [10]}],
               'story_400002_LindaiyuAppearance': ['7d017f7d216149e5f4da9c9c4dd16fd1975424cdb359a4352decbc5e42ceb51c',
                                                   3,
                                                   12,
                                                   {}],
               'story_400003_QueenOfHatred': ['da8ad5c01a4a3fff8cbf5fa2e13a8909e3b3cbd1bd328e3dd8cb34ec59dc99cf',
                                              7,
                                              19,
                                              {'6SV-019-003': [7],
                                               '6SV-019-004': [8],
                                               '6SV-020-001': [9],
                                               '6SV-023': [10],
                                               '6SV-024': [11],
                                               '6SV-025': [12],
                                               '6SV-026': [13]}],
               'story_400005_Jiashichun_CultivationAppearance': ['7a65b5e9a4077c8168c3f9d12b329e4b7487a91a873200a0bcb981b7932a7515',
                                                                 9,
                                                                 26,
                                                                 {'battle_react_400005_301': [9],
                                                                  'battle_react_400005_303': [16],
                                                                  'battle_react_400005_304': [16],
                                                                  'battle_react_400005_305': [16],
                                                                  'battle_react_400005_402': [11]}],
               'story_400006_VespaAppearance': ['4fe8b3cefff3f65188188951299aada6d20eab35de9c89fe5346b606002780a2',
                                                9,
                                                28,
                                                {'9SV-BAT1-04_2': [9],
                                                 '9SV-BAT1-06_2-01': [11],
                                                 '9SV-BAT1-BR3-3': [15],
                                                 '9SV-BAT1-BR3-5': [15],
                                                 '9SV-BAT1-BR4-5-01': [16]}],
               'story_400007_LCE_AlyssaAppearance': ['70fb39a8628ac0ca202059efa51e44d55f5521f71e8faccfb6963ef70e4499e6',
                                                     4,
                                                     13,
                                                     {'9SV-BAT11-03': [9], '9SV-BAT11-04-2': [10]}],
               'story_400008_LCE_HoheheimAppearance': ['209cd63ef37687f42893ae4e413ef53abb9f1234e5243e4e4cb4aae2f51a4cd9',
                                                       3,
                                                       8,
                                                       {}],
               'story_400010_MosesAppearance': ['d9424391d11a5a442f4b6f55ba4086653edd87ba675ae8b14faae77989150835',
                                                7,
                                                11,
                                                {}],
               'story_400011_EzraAppearance': ['2c19ed50872eb269a24b20ef3fd2b5666e7f680ae91d0061ada657fa1902c94e',
                                               5,
                                               23,
                                               {'9SV-BAT6-BR1-3': [7],
                                                '9SV-BAT6-BR2-2': [10],
                                                '9SV-BAT6-BR3-3': [8],
                                                '9SV-BAT6-BR3-7': [9],
                                                '9SV-BAT6-BR3-8': [9]}],
               'story_400012_VergiliusAppearance': ['0bbf6b75b09c6a1baba24144d400062a36b189145c7d5288da6e1b5cef635714',
                                                    5,
                                                    17,
                                                    {}],
               'story_400012_Vergilius_EgoAppearance': ['a27d44b031588d64ad2ab1b0b0afab01aaf1bc1483c6d431af74f243a694ab98',
                                                        5,
                                                        17,
                                                        {}],
               'story_400013_Sinclair_FutureAppearance': ['9df28000b54d5599358532a195fbb459006ae42811b2b69d2a3d0d0c6dcb4ba9',
                                                          6,
                                                          17,
                                                          {'9SV-BAT12-04-3': [10],
                                                           '9SV-BAT12-05-3': [11],
                                                           '9SV-BAT12-BR3-7': [9]}],
               'story_400025_YiSang_KidAppearance': ['4b7ba6ff28b2f41c38c02483c555b8e40c8070bdc27286dbf92810dc322ec338',
                                                     3,
                                                     7,
                                                     {'battle_s3_400025_1': [9]}],
               'story_400026_Faust_KidAppearance': ['6d5c6f11a65c13d08d0fb57af99539e98182cb05d899c9f0cea7111f7bf2fd26',
                                                    3,
                                                    6,
                                                    {}],
               'story_400027_Donquixote_KidAppearance': ['7bc5d92fa359a487f5e35440e6091369c90bcb589d405b0ce8a4c4bdc9a0ad85',
                                                         3,
                                                         6,
                                                         {'battle_s3_400027_1': [9]}],
               'story_400028_Ryoshu_KidAppearance': ['e0f70014b4b8619532f40a132e04b3245fc9c1b824a4c80be0c303238cff98d9',
                                                     3,
                                                     8,
                                                     {'battle_s3_400028_1': [9]}],
               'story_400029_Meursault_KidAppearance': ['5ebd4db77b90e617a808275d0bd515a6e5787bfbbd5434cba4efa176169eb22b',
                                                        3,
                                                        9,
                                                        {'battle_s3_400029_1': [9]}],
               'story_400030_Honglu_KidAppearance': ['e37eefa74a4a92f072a7f02ce53ed53673758df0e722fba72ec1a0a9e02851d5',
                                                     3,
                                                     7,
                                                     {'battle_s3_400030_1': [9]}],
               'story_400031_Heathcliff_KidAppearance': ['20cada31be0373f8d533d821eac61f13d73f8628cc59b6fa1c4d7e73c82e3384',
                                                         3,
                                                         6,
                                                         {'battle_s3_400031_1': [9]}],
               'story_400032_Ishmael_KidAppearance': ['9a05a9198422248b36eabf3312aafaeefd2c4a0bc46a84524287233baefc317e',
                                                      3,
                                                      5,
                                                      {'battle_s3_400032_1': [9]}],
               'story_400033_Rodion_KidAppearance': ['fd684f335434bc123693d068dc089db077a0f2175278b69b17e6316d74b080eb',
                                                     3,
                                                     9,
                                                     {'battle_s3_400033_1': [9]}],
               'story_400034_Sinclair_KidAppearance': ['0379272707fb806b3a7c6a6f31530dcf7148d4eb0f47ca280240265da0ad8669',
                                                       3,
                                                       9,
                                                       {'battle_s3_400034_1': [9]}],
               'story_400035_Outis_KidAppearance': ['4ed8937c47f17938ee93f4ec3fd94979d61b0dc9019064b3b16d9b795e68197e',
                                                    3,
                                                    9,
                                                    {}],
               'story_400036_Gregor_KidAppearance': ['3be65f77048619888da2a6bd9df8b1f0721e6bdb4a9e69ef78cd7edeb7c6420f',
                                                     3,
                                                     6,
                                                     {'battle_s3_400036_1': [9]}],
               'story_400037_MiddleFinger_discipleAllyAppearance': ['2940f93a426f2cdc62ec04c1b2b2435ca36edc68f05ca42785d1db518bdff062',
                                                                    6,
                                                                    24,
                                                                    {'9SV-051-03': [11]}],
               'story_400040_LCD_KimSatGatAppearance': ['727ef88b05c730747b1818348188ce943dbd4b1f722076e837d19fc528af633e',
                                                        5,
                                                        16,
                                                        {}],
               'story_400041_LittleBuffeAppearance': ['b5424c148e95b42d85bc13feecb8f6344a3c423f18eaf6a6751f8366d4036613',
                                                      4,
                                                      8,
                                                      {'10SV-039_2': [8]}],
               'story_400041_LittleBuffe_2pAppearance': ['11494d426afc05cfd84694ec7b47fbda390e085ccfeb1bc0182f9e3c04a642fa',
                                                         14,
                                                         25,
                                                         {'10SV-038_a_1': [7],
                                                          '10SV-038_a_2': [7],
                                                          '10SV-039_2': [8],
                                                          '10SV-040': [25],
                                                          '10SV-044_a_1': [12, 29],
                                                          '10SV-044_a_2': [12, 29],
                                                          '10SV-044_a_3': [12, 29],
                                                          '10SV-044_b_1': [12, 29],
                                                          '10SV-044_b_2': [12, 29],
                                                          '10SV-044_b_3': [12, 29]}],
               'story_400041_LittleBuffe_3pAppearance': ['c6a3f252c9f4856ba5ab5d6d4eec37d4dc44660cb9895164e58cd90778defb69',
                                                         9,
                                                         17,
                                                         {'10SV-038_a_1': [7],
                                                          '10SV-038_a_2': [7],
                                                          '10SV-040': [8],
                                                          '10SV-044_a_1': [12],
                                                          '10SV-044_a_2': [12],
                                                          '10SV-044_a_3': [12],
                                                          '10SV-044_b_1': [12],
                                                          '10SV-044_b_2': [12],
                                                          '10SV-044_b_3': [12]}],
               'story_40501_Meursault_KimSatGatBeforeAppearance': ['c8ff7110ac7bc801a91ad6563c121661afa788afe8855cb809a6a20f3aa1d4ee',
                                                                   4,
                                                                   13,
                                                                   {}],
               'story_8099_MiddleFinger_RicardoAppearance': ['42a9783029c645b9000403a896f6465c44d99e1d2c28e0538d04a9ffd0a5d9a3',
                                                             7,
                                                             13,
                                                             {}],
               'story_8099_MiddleFinger_Ricardo_2Appearance': ['68fcb1ba4e4e1ae0bdaf657dfcbdd42c537342b3e3d876644a2bb749cc518f24',
                                                               10,
                                                               19,
                                                               {'7SV-BV-024-2': [11],
                                                                '7SV-BV-024-3': [11],
                                                                'battle_8099_s2_2-01': [15, 16],
                                                                'battle_8099_s2_2-02': [15, 16]}],
               'story_8105_AhabAppearance': ['20a3245e4daa11399703f5b7d491f1829e9eee8431b84f8e3328e1b98f670d99',
                                             5,
                                             13,
                                             {}],
               'story_8106_Ahab_AwakenAppearance': ['855b7ea478bf93a3b8db1a7b43f1cd1c0d79ab32c1fe97ffd76dfd5b717837b5',
                                                    9,
                                                    19,
                                                    {}],
               'story_8113_SantaOgreAppearance': ['304b84a86b7ce981c7b189180f12464fc35586bf7a2ef3c58b63f4d39f0a77cd',
                                                  3,
                                                  6,
                                                  {'5SV-001': [9]}],
               'story_8153_KimSatGat_ErodeAppearance': ['486965c65a8fb38a6135e477a8095431d940d27d4d512b7a9c395cfd32062967',
                                                        6,
                                                        16,
                                                        {'5SV-007': [11]}],
               'story_8173_MaouHeathclif_Main2Appearance': ['a29a186a5102f5d1f1891f43495842324955edc7b003839f1248f9d5c827cff9',
                                                            9,
                                                            19,
                                                            {'battle_s5_8173_1-01': [15]}],
               'story_8173_MaouHeathclif_RideAppearance': ['162c303b741098af574f606a2c8402b44bca0ecd480ea859609d9f62a24731ac',
                                                           9,
                                                           19,
                                                           {'battle_s5_8173_1-01': [15]}],
               'story_8174_CathyAppearance': ['13689726c09f72ad2e84eff6f6cab8ce40086be59a1e1fe2862217e382ac8aee',
                                              3,
                                              3,
                                              {}],
               'story_8277_TimeGolemAppearance': ['3390eaf0f0851820465de8dcb4a2ca43575072d29978b84e357011f79839abf4',
                                                  5,
                                                  12,
                                                  {}],
               'story_8278_TimeGolemAppearance': ['3b639962e862146198bf47236594879753045d5278a39c1bafaf0c0ff5a63026',
                                                  6,
                                                  12,
                                                  {'6SV-007': [11]}],
               'story_8350_CassetteAppearance': ['2f7c613f7b261c558e9ce16a9317ff87ea6fdd5b5aa77a7e9508deb73df997b8',
                                                 8,
                                                 22,
                                                 {'6SV-010-001': [9],
                                                  '6SV-010-002': [10],
                                                  '6SV-010-003-01': [11],
                                                  '6SV-013-001': [13],
                                                  '6SV-013-002': [12, 14]}],
               'story_8372_Barber_NicoleAppearance': ['2926d290365cc2d742163273494ab5fb5e2a4c1816cf6bc67b7e24ffd57696e8',
                                                      6,
                                                      13,
                                                      {}],
               'story_8378_Priest_BossAppearance': ['d8c15c26c1b7d2a0c82fd9b19f22d333d8ec3a54cecbb4775ec8bcfda0f75f7c',
                                                    6,
                                                    12,
                                                    {}],
               'story_8380_SanchoAppearance': ['0fdb732cfc67835e87181713ddc7623a331e9878eeecb0ab3fcd852e4b7031b1',
                                               11,
                                               24,
                                               {'7SV-050-01': [11],
                                                '7SV-050-02': [12],
                                                '7SV-050-03': [11],
                                                '7SV-051-01': [12],
                                                '7SV-051-02-01': [15],
                                                '7SV-053-01': [14],
                                                '7SV-053-03': [10],
                                                '7SV-053-04': [14]}],
               'story_8381_Dulcinea_BossAppearance': ['396396f27fd31ec46c6a2a3c41e1d95e8bffe125fc7f92b6056dc8c37c399976',
                                                      8,
                                                      14,
                                                      {'7SV-042': [14]}],
               'story_8390_RealDon_1pAppearance': ['e8ab72607fd8434d8832caa909d502618386f4a79af7e1a5169e1a79b5620fdb',
                                                   2,
                                                   5,
                                                   {}],
               'story_8410_RealDon_2pAppearance': ['0bbb19f3ed40b41b0caa0cab4d2c20dd95509054e50ad83ad463eae76e7a3d9d',
                                                   11,
                                                   24,
                                                   {}],
               'story_8582_Ahab_Awaken_MirrorAppearance': ['ad25ea53496221dda58ced98da162e0733c69eb196c7553f326c3c6d13d1e4a1',
                                                           9,
                                                           19,
                                                           {}],
               'story_8999_VergiliusKkomiAppearance': ['77e1346fd04643dfaf92f2441bda097be80e9c9a84b32255058e4858cd347806',
                                                       6,
                                                       9,
                                                       {'special_vergil_s3': [10], 'special_vergil_s4-01': [12]}],
               'story_90187_Sweepers_AAppearance': ['a9900ad891b5ed4bdeba23291ece047dc70526a5831a33167867bcd59e9573ec',
                                                    4,
                                                    8,
                                                    {}],
               'story_90188_Sweepers_BAppearance': ['97c57e5ba5153f57e75ef47a3b432c700495297d973aefcca9f248ce2be68b52',
                                                    5,
                                                    9,
                                                    {}],
               'story_90189_Sweepers_CAppearance': ['2a436f681cfba4bfe0e743c332740cbabe3798500671e31ec3fc2fb3ef939c95',
                                                    5,
                                                    9,
                                                    {}],
               'story_90190_Sweepers_DAppearance': ['01fa9a27300dc6d6f8ca633bbb486be8a99a01b6962a09433cc3de24d1ef22ef',
                                                    4,
                                                    8,
                                                    {}],
               'story_91018_CyborgFixer_Blood_SwordAppearance': ['f4f0b632453e15d45b56550bf8c38ba2e5ed6014ab84ed3f2850af2096101f69',
                                                                 5,
                                                                 11,
                                                                 {'6SV-017_2': [11], '6SV-017_2-02': [9]}],
               'story_91020_MiddleFinger_MiddleBroAppearance': ['84e9676c255df4c8246cf8bc2f8a8a793a7c79838e240d3c037efcd98f4fee0d',
                                                                5,
                                                                10,
                                                                {'7SV-BV-028_3': [9],
                                                                 '7SV-BV-029_1': [10],
                                                                 '7SV-BV-029_2': [10],
                                                                 '7SV-BV-029_3': [10]}],
               'story_91026_Sinclair_Base_TrainingAppearance': ['55e7d63f271650cab74c6899cef165a628a101355b60e39e8cc6ea996805d7b4',
                                                                4,
                                                                12,
                                                                {}],
               'story_91063_Pin_AAppearance': ['1089f23c5174d36e885069035f3d00e01710d2caaed08111b1dfff5848387538',
                                               3,
                                               5,
                                               {}],
               'story_91064_Pin_BAppearance': ['de975841c7d2cf70331d0099a26cdd438dc2cb97a8aacf5e0d068be1339e1fc7',
                                               3,
                                               5,
                                               {'10SV-100-02': [9]}]},
 'forms': {'story_10215_Faust_Ring_Disciple_CastOffAppearance': '10215',
           'story_10314_Donquixote_Index_Disciple_AwakenAppearance': '10314',
           'story_10401_Ryoshu_Base_CP9Appearance': '10401',
           'story_10701_Heathclif_Base_C6Appearance': '10701',
           'story_10710_Heathclif_WHunt_RideAppearance': '10710',
           'story_10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance': '10915',
           'story_11009_Sinclair_Philip_AwakenAppearance': '11009',
           'story_11016_Sinclair_Buffet_PerfectAppearance': '11016'},
 'looks': {'story_10215_Faust_Ring_Disciple_CastOffAppearance': [['story_10215_Faust_Ring_Disciple_CastOffAppearance',
                                                                  '10215_Faust_Ring_Disciple_CastOffAppearance',
                                                                  'SD_Personality/10215_Faust_Ring_Disciple_CastOffAppearance.prefab',
                                                                  '10215',
                                                                  38,
                                                                  0,
                                                                  {'BattleSpeechBubbleDlg.json': {'battle_break_10215_1': 1,
                                                                                                  'battle_dead_10215_1': 1,
                                                                                                  'battle_endcommand_10215_1': 1,
                                                                                                  'battle_enemy_break_10215_1': 1,
                                                                                                  'battle_kill_10215_1': 1,
                                                                                                  'battle_s2_10215_1_1': 1,
                                                                                                  'battle_s3_10215_1_1': 1,
                                                                                                  'battle_select_10215_1': 1,
                                                                                                  'battle_special_10215_1': 1,
                                                                                                  'battle_special_10215_2': 1,
                                                                                                  'battle_special_10215_3': 1}}]],
           'story_10314_Donquixote_Index_Disciple_AwakenAppearance': [['story_10314_Donquixote_Index_Disciple_AwakenAppearance',
                                                                       '10314_Donquixote_Index_Disciple_AwakenAppearance',
                                                                       'SD_Personality/10314_Donquixote_Index_Disciple_AwakenAppearance.prefab',
                                                                       '10314',
                                                                       42,
                                                                       0,
                                                                       {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT10-05-2': 1,
                                                                                                              '9SV-BAT10-06': 1,
                                                                                                              '9SV-BAT10-07': 1,
                                                                                                              '9SV-BAT9-11': 1,
                                                                                                              '9SV-BAT9-12': 1,
                                                                                                              '9SV-BAT9-13': 1},
                                                                        'BattleSpeechBubbleDlg.json': {'battle_break_10314_1': 1,
                                                                                                       'battle_dead_10314_1': 1,
                                                                                                       'battle_endcommand_10314_1': 1,
                                                                                                       'battle_enemy_break_10314_1': 1,
                                                                                                       'battle_kill_10314_1': 1,
                                                                                                       'battle_s3_10314_1_4': 1,
                                                                                                       'battle_select_10314_1': 1,
                                                                                                       'battle_special_10314_1': 1,
                                                                                                       'battle_special_10314_2': 1,
                                                                                                       'battle_special_10314_2-01': 1,
                                                                                                       'battle_special_10314_3': 1,
                                                                                                       'battle_special_10314_4': 1,
                                                                                                       'battle_special_10314_5': 1,
                                                                                                       'battle_special_10314_6': 1,
                                                                                                       'battle_special_10314_7': 1}}]],
           'story_10401_Ryoshu_Base_CP9Appearance': [['story_10401_Ryoshu_Base_CP9Appearance',
                                                      '10401_Ryoshu_Base_CP9Appearance',
                                                      'SD_Personality/10401_Ryoshu_Base_CP9Appearance.prefab',
                                                      '10401',
                                                      14,
                                                      0,
                                                      {'BattleSpeechBubbleDlg.json': {'battle_break_10401_1': 1,
                                                                                      'battle_endcommand_10401_1': 1,
                                                                                      'battle_enemy_break_10401_1': 1,
                                                                                      'battle_kill_10401_1': 1,
                                                                                      'battle_select_10401_1': 1}}]],
           'story_10701_Heathclif_Base_C6Appearance': [['story_10701_Heathclif_Base_C6Appearance',
                                                        '10701_Heathclif_Base_C6Appearance',
                                                        'SD_Personality/10701_Heathclif_Base_C6Appearance.prefab',
                                                        '10701',
                                                        17,
                                                        0,
                                                        {'BattleSpeechBubbleDlg.json': {'battle_break_10701_1': 1,
                                                                                        'battle_endcommand_10701_1': 1,
                                                                                        'battle_enemy_break_10701_1': 1,
                                                                                        'battle_kill_10701_1': 1,
                                                                                        'battle_select_10701_1': 1}}]],
           'story_10710_Heathclif_WHunt_RideAppearance': [['story_10710_Heathclif_WHunt_RideAppearance',
                                                           '10710_Heathclif_WHunt_RideAppearance',
                                                           'SD_Personality/10710_Heathclif_WHunt_RideAppearance.prefab',
                                                           '10710',
                                                           57,
                                                           0,
                                                           {'BattleSpeechBubbleDlg.json': {'battle_add_10710_1': 1,
                                                                                           'battle_add_10710_2': 1,
                                                                                           'battle_add_10710_3': 1,
                                                                                           'battle_break_10710_1': 1,
                                                                                           'battle_dead_10710_1': 1,
                                                                                           'battle_endcommand_10710_1': 1,
                                                                                           'battle_enemy_break_10710_1': 1,
                                                                                           'battle_kill_10710_1': 1,
                                                                                           'battle_react_10710_1': 1,
                                                                                           'battle_react_10710_2': 1,
                                                                                           'battle_react_10710_3': 1,
                                                                                           'battle_react_10710_4': 1,
                                                                                           'battle_react_10710_5': 1,
                                                                                           'battle_react_10710_6': 1,
                                                                                           'battle_react_10710_7': 1,
                                                                                           'battle_s2_10710_1_1_txt-01': 1,
                                                                                           'battle_s2_10710_ride_1': 1,
                                                                                           'battle_s3_10710_1_1_txt': 1,
                                                                                           'battle_s3_10710_1_1_txt-01': 1,
                                                                                           'battle_s3_10710_down_1': 1,
                                                                                           'battle_s3_10710_large_2': 1,
                                                                                           'battle_s3_10710_large_3': 1,
                                                                                           'battle_s3_10710_ride_1': 1,
                                                                                           'battle_s3_10710_ride_4': 1,
                                                                                           'battle_select_10710_1': 1,
                                                                                           'battle_select_10710_2': 1,
                                                                                           'battle_select_10710_3': 1}}]],
           'story_1079': [['story_1079',
                           '1079_Sancho_BerserkAppearance',
                           'SD_Enemy/1079_Sancho_BerserkAppearance.prefab',
                           '1079',
                           26,
                           0,
                           {'BattleSpeechBubbleDlg-a1c9p3.json': {'7SV-BV-010': 1,
                                                                  '7SV-BV-011': 1,
                                                                  '7SV-BV-012': 1,
                                                                  '7SV-BV-014-1_4': 1,
                                                                  '7SV-BV-014-1_5': 1,
                                                                  '7SV-BV-016': 1,
                                                                  '7SV-BV-017': 1,
                                                                  '7SV-BV-018-1_3': 1,
                                                                  '7SV-BV-020-1_3': 1,
                                                                  '7SV-BV-021_1': 1,
                                                                  '7SV-BV-021_2': 1},
                            'BattleSpeechBubbleDlg.json': {'7SV-050-05': 1}}]],
           'story_1082_Distorted_HohenheimAppearance': [['story_1082_Distorted_HohenheimAppearance',
                                                         '1082_Distorted_HohenheimAppearance',
                                                         'SD_Enemy/1082_Distorted_HohenheimAppearance.prefab',
                                                         '1082',
                                                         5,
                                                         0,
                                                         {'BattleSpeechBubbleDlg-a1c9p3.json': {'7SV-BV-005': 1,
                                                                                                '7SV-BV-006': 1,
                                                                                                '7SV-BV-007': 1,
                                                                                                '7SV-BV-008': 1,
                                                                                                '7SV-BV-009': 1}}]],
           'story_10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance': [['story_10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance',
                                                                            '10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance',
                                                                            'SD_Personality/10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance.prefab',
                                                                            '10915',
                                                                            49,
                                                                            0,
                                                                            {'BattleSpeechBubbleDlg.json': {'battle_break_10915_1': 1,
                                                                                                            'battle_dead_10915_1': 1,
                                                                                                            'battle_endcommand_10915_1': 1,
                                                                                                            'battle_enemy_break_10915_1': 1,
                                                                                                            'battle_kill_10915_1': 1,
                                                                                                            'battle_s3_10915_1_1': 1,
                                                                                                            'battle_s3_10915_1_5': 1,
                                                                                                            'battle_select_10915_1': 1,
                                                                                                            'battle_special_10915_1_1': 1,
                                                                                                            'battle_special_10915_1_2': 1,
                                                                                                            'battle_special_10915_1_3': 1,
                                                                                                            'battle_special_10915_2_1': 1,
                                                                                                            'battle_special_10915_2_2': 1,
                                                                                                            'battle_special_10915_2_3': 1,
                                                                                                            'battle_special_10915_3': 1,
                                                                                                            'battle_special_10915_4': 1,
                                                                                                            'battle_special_10915_5': 1}}]],
           'story_11009_Sinclair_Philip_AwakenAppearance': [['story_11009_Sinclair_Philip_AwakenAppearance',
                                                             '11009_Sinclair_Philip_AwakenAppearance',
                                                             'SD_Personality/11009_Sinclair_Philip_AwakenAppearance.prefab',
                                                             '11009',
                                                             58,
                                                             0,
                                                             {'BattleSpeechBubbleDlg.json': {'battle_break_11009_1': 1,
                                                                                             'battle_dead_11009_1': 1,
                                                                                             'battle_dead_11009_2': 1,
                                                                                             'battle_endcommand_11009_1': 1,
                                                                                             'battle_endcommand_11009_2': 1,
                                                                                             'battle_enemy_break_11009_1': 1,
                                                                                             'battle_kill_11009_1': 1,
                                                                                             'battle_kill_11009_2': 1,
                                                                                             'battle_s3_11009_1_1': 1,
                                                                                             'battle_s3_11009_1_2': 1,
                                                                                             'battle_s3_11009_2_1': 1,
                                                                                             'battle_s3_11009_2_2': 1,
                                                                                             'battle_select_11009_1': 1,
                                                                                             'battle_special_11009_1': 1,
                                                                                             'battle_special_11009_10': 1,
                                                                                             'battle_special_11009_2': 1,
                                                                                             'battle_special_11009_3': 1,
                                                                                             'battle_special_11009_4': 1,
                                                                                             'battle_special_11009_5': 1,
                                                                                             'battle_special_11009_6': 1,
                                                                                             'battle_special_11009_7': 1,
                                                                                             'battle_special_11009_8': 1,
                                                                                             'battle_special_11009_9': 1}}]],
           'story_11016_Sinclair_Buffet_PerfectAppearance': [['story_11016_Sinclair_Buffet_PerfectAppearance',
                                                              '11016_Sinclair_Buffet_PerfectAppearance',
                                                              'SD_Personality/11016_Sinclair_Buffet_PerfectAppearance.prefab',
                                                              '11016',
                                                              115,
                                                              0,
                                                              {'BattleSpeechBubbleDlg.json': {'battle_break_11016_1': 1,
                                                                                              'battle_break_11016_2': 1,
                                                                                              'battle_dead_11016_1': 1,
                                                                                              'battle_dead_11016_2': 1,
                                                                                              'battle_endcommand_11016_1': 1,
                                                                                              'battle_endcommand_11016_2': 1,
                                                                                              'battle_enemy_break_11016_1': 1,
                                                                                              'battle_enemy_break_11016_2': 1,
                                                                                              'battle_kill_11016_1': 1,
                                                                                              'battle_kill_11016_2': 1,
                                                                                              'battle_s2_11016_1_b': 1,
                                                                                              'battle_s2_11016_2_1': 1,
                                                                                              'battle_s2_11016_2_4': 1,
                                                                                              'battle_s3_11016_1_1': 1,
                                                                                              'battle_s3_11016_1_2': 1,
                                                                                              'battle_s3_11016_1_3': 1,
                                                                                              'battle_s3_11016_2_1': 1,
                                                                                              'battle_s3_11016_2_1-01': 1,
                                                                                              'battle_s3_11016_2_2': 1,
                                                                                              'battle_s3_11016_2_2-01': 1,
                                                                                              'battle_s3_11016_2_3': 1,
                                                                                              'battle_s3_11016_2_3-01': 1,
                                                                                              'battle_select_11016_1': 1,
                                                                                              'battle_select_11016_2': 1,
                                                                                              'battle_special_11016_10_a': 1,
                                                                                              'battle_special_11016_10_b': 1,
                                                                                              'battle_special_11016_11': 1,
                                                                                              'battle_special_11016_12_a': 1,
                                                                                              'battle_special_11016_12_b': 1,
                                                                                              'battle_special_11016_13': 1,
                                                                                              'battle_special_11016_14_a': 1,
                                                                                              'battle_special_11016_14_b': 1,
                                                                                              'battle_special_11016_1_a': 1,
                                                                                              'battle_special_11016_1_b': 1,
                                                                                              'battle_special_11016_2_a': 1,
                                                                                              'battle_special_11016_2_b': 1,
                                                                                              'battle_special_11016_3': 1,
                                                                                              'battle_special_11016_4_a': 1,
                                                                                              'battle_special_11016_4_b': 1,
                                                                                              'battle_special_11016_5': 1,
                                                                                              'battle_special_11016_6': 1,
                                                                                              'battle_special_11016_7': 1,
                                                                                              'battle_special_11016_8': 1,
                                                                                              'battle_special_11016_9_b_2': 1}}]],
           'story_1135_NLONL_ContemptSpiral_JiahuanAppearance': [['story_1135_NLONL_ContemptSpiral_JiahuanAppearance',
                                                                  '1135_NLONL_ContemptSpiral_JiahuanAppearance',
                                                                  'SD_Enemy/1135_NLONL_ContemptSpiral_JiahuanAppearance.prefab',
                                                                  '1135',
                                                                  11,
                                                                  0,
                                                                  {'BattleSpeechBubbleDlg.json': {'8SV-034': 1,
                                                                                                  '8SV-035': 1,
                                                                                                  '8SV-036': 1,
                                                                                                  '8SV-037': 1,
                                                                                                  '8SV-038': 1}}]],
           'story_1136_NLONL_DerSchutze_GuboAppearance': [['story_1136_NLONL_DerSchutze_GuboAppearance',
                                                           '1136_NLONL_DerSchutze_GuboAppearance',
                                                           'SD_Enemy/1136_NLONL_DerSchutze_GuboAppearance.prefab',
                                                           '1136',
                                                           11,
                                                           0,
                                                           {'BattleSpeechBubbleDlg.json': {'8SV-039': 1,
                                                                                           '8SV-040': 1,
                                                                                           '8SV-041': 1,
                                                                                           '8SV-042': 1}}]],
           'story_1137_JiaqiuAppearance': [['story_1137_JiaqiuAppearance',
                                            '1137_JiaqiuAppearance',
                                            'SD_Enemy/1137_JiaqiuAppearance.prefab',
                                            '1137',
                                            16,
                                            0,
                                            {'BattleSpeechBubbleDlg.json': {'8SV-020': 1,
                                                                            '8SV-023': 1,
                                                                            '8SV-024': 1,
                                                                            'battle_1137_FirstKill': 0}}]],
           'story_1145_Thumb_LeiHengAppearance': [['story_1145_Thumb_LeiHengAppearance',
                                                   '1145_Thumb_LeiHengAppearance',
                                                   'SD_Enemy/1145_Thumb_LeiHengAppearance.prefab',
                                                   '1145',
                                                   9,
                                                   0,
                                                   {'BattleSpeechBubbleDlg.json': {'8SV-027': 1, '8SV-031': 1}}]],
           'story_1146_Elder_1Appearance': [['story_1146_Elder_1Appearance',
                                             '1146_Elder_1Appearance',
                                             'SD_Abnormality/1146_Elder_1Appearance.prefab',
                                             '1146',
                                             6,
                                             0,
                                             {}]],
           'story_1152_Elder_2Appearance': [['story_1152_Elder_2Appearance',
                                             '1152_Elder_2Appearance',
                                             'SD_Abnormality/1152_Elder_2Appearance.prefab',
                                             '1152',
                                             20,
                                             0,
                                             {'BattleSpeechBubbleDlg.json': {'8SV-051': 1,
                                                                             '8SV-052': 1,
                                                                             '8SV-053': 1,
                                                                             '8SV-054': 1,
                                                                             '8SV-056': 1,
                                                                             '8SV-057': 1,
                                                                             '8SV-058': 1,
                                                                             '8SV-059': 1,
                                                                             '8SV-060': 1,
                                                                             '8SV-061': 1}}]],
           'story_1306_Thumb_DiscipleAppearance': [['story_1306_Thumb_DiscipleAppearance',
                                                    '1306_Thumb_DiscipleAppearance',
                                                    'SD_Enemy/1306_Thumb_DiscipleAppearance.prefab',
                                                    '1306',
                                                    23,
                                                    0,
                                                    {'BattleSpeechBubbleDlg-a1c9p1.json': {'9SV-BAT7-02': 1,
                                                                                           '9SV-BAT7-03': 1,
                                                                                           '9SV-BAT7-03-01': 1,
                                                                                           '9SV-BAT7-04': 1,
                                                                                           '9SV-BAT7-05': 1,
                                                                                           '9SV-BAT7-06': 1,
                                                                                           '9SV-BAT7-07': 1},
                                                     'BattleSpeechBubbleDlg.json': {'9SV-BAT7-00-01': 1,
                                                                                    '9SV-BAT7-00-04': 1,
                                                                                    '9SV-BAT7-00-05': 1}}]],
           'story_1314_Thumb_FatherAppearance': [['story_1314_Thumb_FatherAppearance',
                                                  '1314_Thumb_FatherAppearance',
                                                  'SD_Enemy/1314_Thumb_FatherAppearance.prefab',
                                                  '1314',
                                                  28,
                                                  0,
                                                  {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT8-06-1': 1,
                                                                                         '9SV-BAT8-06-3': 1,
                                                                                         '9SV-BAT8-06-4-01': 1,
                                                                                         '9SV-BAT8-07-1': 1,
                                                                                         '9SV-BAT8-08': 1,
                                                                                         '9SV-BAT8-12': 1,
                                                                                         '9SV-BAT8-12-01': 1,
                                                                                         '9SV-BAT8-13': 1,
                                                                                         '9SV-BAT8-14-1': 1,
                                                                                         '9SV-BAT8-15': 1,
                                                                                         '9SV-BAT8-BR5-2-01': 1}}]],
           'story_1318_Pinky_DiscipleAppearance': [['story_1318_Pinky_DiscipleAppearance',
                                                    '1318_Pinky_DiscipleAppearance',
                                                    'SD_Enemy/1318_Pinky_DiscipleAppearance.prefab',
                                                    '1318',
                                                    2,
                                                    0,
                                                    {'BattleSpeechBubbleDlg-a1c9p1.json': {'9SV-BAT4-03': 1,
                                                                                           '9SV-BAT4-04': 1}}]],
           'story_1319_RingFinger_DiscipleAppearance': [['story_1319_RingFinger_DiscipleAppearance',
                                                         '1319_RingFinger_DiscipleAppearance',
                                                         'SD_Enemy/1319_RingFinger_DiscipleAppearance.prefab',
                                                         '1319',
                                                         4,
                                                         3,
                                                         {'BattleSpeechBubbleDlg-a1c9p1.json': {'9SV-BAT16-01': 1,
                                                                                                '9SV-BAT16-07': 1,
                                                                                                '9SV-BAT16-08': 1,
                                                                                                '9SV-BAT16-09': 1}}],
                                                        ['story_1336_RingFinger_Disciple_CastoffAppearance',
                                                         '1336_RingFinger_Disciple_CastoffAppearance',
                                                         'SD_Enemy/1336_RingFinger_Disciple_CastoffAppearance.prefab',
                                                         '1336',
                                                         15,
                                                         0,
                                                         {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT16-13-1': 1,
                                                                                                '9SV-BAT16-14-1': 1,
                                                                                                '9SV-BAT16-15': 1,
                                                                                                '9SV-BAT16-19': 1}}]],
           'story_1322_Pinky_Father2pAppearance': [['story_1322_Pinky_Father2pAppearance',
                                                    '1322_Pinky_Father2pAppearance',
                                                    'SD_Enemy/1322_Pinky_Father2pAppearance.prefab',
                                                    '1322',
                                                    12,
                                                    0,
                                                    {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT14-03': 1}}]],
           'story_1322_Pinky_FatherAppearance': [['story_1322_Pinky_FatherAppearance',
                                                  '1322_Pinky_FatherAppearance',
                                                  'SD_Enemy/1322_Pinky_FatherAppearance.prefab',
                                                  '1322',
                                                  12,
                                                  0,
                                                  {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT14-03': 1}}]],
           'story_1325_Index_Disciple_NormalAppearance': [['story_1325_Index_Disciple_NormalAppearance',
                                                           '1325_Index_Disciple_NormalAppearance',
                                                           'SD_Enemy/1325_Index_Disciple_NormalAppearance.prefab',
                                                           '1325',
                                                           10,
                                                           2,
                                                           {'BattleSpeechBubbleDlg-a1c9p2.json': {'9SV-BAT18-01': 1,
                                                                                                  '9SV-BAT18-02': 1,
                                                                                                  '9SV-BAT18-03': 1,
                                                                                                  '9SV-BAT18-04': 1,
                                                                                                  '9SV-BAT18-05': 1,
                                                                                                  '9SV-BAT18-06': 1,
                                                                                                  '9SV-BAT18-07': 1,
                                                                                                  '9SV-BAT18-11': 1,
                                                                                                  '9SV-BAT18-12': 1,
                                                                                                  '9SV-BAT18-13-1': 1}}],
                                                          ['story_1325_Index_discipleAppearance',
                                                           '1325_Index_discipleAppearance',
                                                           'SD_Enemy/1325_Index_discipleAppearance.prefab',
                                                           '1325',
                                                           10,
                                                           2,
                                                           {'BattleSpeechBubbleDlg-a1c9p2.json': {'9SV-BAT18-01': 1,
                                                                                                  '9SV-BAT18-02': 1,
                                                                                                  '9SV-BAT18-03': 1,
                                                                                                  '9SV-BAT18-04': 1,
                                                                                                  '9SV-BAT18-05': 1,
                                                                                                  '9SV-BAT18-06': 1,
                                                                                                  '9SV-BAT18-07': 1,
                                                                                                  '9SV-BAT18-11': 1,
                                                                                                  '9SV-BAT18-12': 1,
                                                                                                  '9SV-BAT18-13-1': 1}}]],
           'story_1327_MiddleFinger_fatherAppearance': [['story_1327_MiddleFinger_fatherAppearance',
                                                         '1327_MiddleFinger_fatherAppearance',
                                                         'SD_Enemy/1327_MiddleFinger_fatherAppearance.prefab',
                                                         '1327',
                                                         31,
                                                         0,
                                                         {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT3-06_1': 1,
                                                                                                '9SV-BAT3-BR5-1': 1,
                                                                                                '9SV-BAT3-BR7-2': 1,
                                                                                                '9SV-BAT3-BR7-3': 1,
                                                                                                '9SV-BAT3-BR8-4': 1,
                                                                                                '9SV-BAT3-BR9-1-02': 1}}],
                                                        ['story_1327_MiddleFinger_father_Phase4Appearance',
                                                         '1327_MiddleFinger_father_Phase4Appearance',
                                                         'SD_Enemy/1327_MiddleFinger_father_Phase4Appearance.prefab',
                                                         '1327',
                                                         31,
                                                         0,
                                                         {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT3-06_1': 1,
                                                                                                '9SV-BAT3-BR5-1': 1,
                                                                                                '9SV-BAT3-BR7-2': 1,
                                                                                                '9SV-BAT3-BR7-3': 1,
                                                                                                '9SV-BAT3-BR8-4': 1,
                                                                                                '9SV-BAT3-BR9-1-02': 1}}]],
           'story_1328_MiddleFinger_discipleAppearance': [['story_1328_MiddleFinger_discipleAppearance',
                                                           '1328_MiddleFinger_discipleAppearance',
                                                           'SD_Enemy/1328_MiddleFinger_discipleAppearance.prefab',
                                                           '1328',
                                                           15,
                                                           0,
                                                           {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT13-03-01': 1,
                                                                                                  '9SV-BAT13-05': 1,
                                                                                                  '9SV-BAT13-06': 1,
                                                                                                  '9SV-BAT13-06-01': 1,
                                                                                                  '9SV-BAT13-06-02': 1,
                                                                                                  '9SV-BAT13-07': 1}}]],
           'story_1331_RingFinger_FatherAppearance': [['story_1331_RingFinger_FatherAppearance',
                                                       '1331_RingFinger_FatherAppearance',
                                                       'SD_Enemy/1331_RingFinger_FatherAppearance.prefab',
                                                       '1331',
                                                       15,
                                                       1,
                                                       {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT15-01': 1,
                                                                                              '9SV-BAT15-04-01': 1,
                                                                                              '9SV-BAT15-05': 1,
                                                                                              '9SV-BAT15-06-2': 1,
                                                                                              '9SV-BAT15-07': 1,
                                                                                              '9SV-BAT15-09': 1,
                                                                                              '9SV-BAT15-11-01': 1}}]],
           'story_1339': [['story_1339',
                           '1339_Gregor_EmperorAppearance',
                           'SD_Enemy/1339_Gregor_EmperorAppearance.prefab',
                           '1339',
                           9,
                           0,
                           {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT9-01': 1,
                                                                  '9SV-BAT9-02': 1,
                                                                  '9SV-BAT9-03': 1,
                                                                  '9SV-BAT9-04': 1,
                                                                  '9SV-BAT9-05': 1,
                                                                  '9SV-BAT9-06': 1,
                                                                  '9SV-BAT9-07': 1,
                                                                  '9SV-BAT9-08': 1,
                                                                  '9SV-BAT9-09': 1}}]],
           'story_1343': [['story_1343',
                           '1343_Ryoshu_LostSelfAppearance',
                           'SD_Personality/1343_Ryoshu_LostSelfAppearance.prefab',
                           '1343',
                           7,
                           0,
                           {}]],
           'story_1347_Index_fatherAppearance': [['story_1347_Index_fatherAppearance',
                                                  '1347_Index_fatherAppearance',
                                                  'SD_Enemy/1347_Index_fatherAppearance.prefab',
                                                  '1347',
                                                  21,
                                                  0,
                                                  {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT17-03': 1,
                                                                                         '9SV-BAT17-04': 1,
                                                                                         '9SV-BAT17-05': 1,
                                                                                         '9SV-BAT17-07': 1,
                                                                                         '9SV-BAT17-08': 1,
                                                                                         '9SV-BAT17-09': 1,
                                                                                         '9SV-BAT17-19': 1,
                                                                                         '9SV-BAT17-20': 1,
                                                                                         '9SV-BAT17-21': 1,
                                                                                         '9SV-BAT17-22': 1,
                                                                                         '9SV-BAT17-23': 1,
                                                                                         '9SV-BAT17-24': 1,
                                                                                         '9SV-BAT17-28': 1,
                                                                                         '9SV-BAT17-29': 1,
                                                                                         '9SV-BAT17-30': 1,
                                                                                         '9SV-BAT17-31': 1,
                                                                                         '9SV-BAT17-32': 1,
                                                                                         '9SV-BAT17-35': 1,
                                                                                         '9SV-BAT17-36': 1,
                                                                                         '9SV-BAT17-38': 1}}],
                                                 ['story_1348_Index_father_Phase2Appearance',
                                                  '1348_Index_father_Phase2Appearance',
                                                  'SD_Enemy/1348_Index_father_Phase2Appearance.prefab',
                                                  '1348',
                                                  0,
                                                  0,
                                                  {}]],
           'story_1353_Pinky_DiscipleAppearance': [['story_1353_Pinky_DiscipleAppearance',
                                                    '1353_Pinky_DiscipleAppearance',
                                                    'SD_Enemy/1353_Pinky_DiscipleAppearance.prefab',
                                                    '1353',
                                                    0,
                                                    0,
                                                    {}]],
           'story_1354_RingFinger_DiscipleAppearance': [['story_1354_RingFinger_DiscipleAppearance',
                                                         '1354_RingFinger_DiscipleAppearance',
                                                         'SD_Enemy/1354_RingFinger_DiscipleAppearance.prefab',
                                                         '1354',
                                                         0,
                                                         3,
                                                         {}]],
           'story_1355_Index_Disciple_NormalAppearance': [['story_1355_Index_Disciple_NormalAppearance',
                                                           '1355_Index_Disciple_NormalAppearance',
                                                           'SD_Enemy/1355_Index_Disciple_NormalAppearance.prefab',
                                                           '1355',
                                                           0,
                                                           2,
                                                           {}],
                                                          ['story_1355_Index_DiscipleAppearance',
                                                           '1355_Index_DiscipleAppearance',
                                                           'SD_Enemy/1355_Index_DiscipleAppearance.prefab',
                                                           '1355',
                                                           0,
                                                           2,
                                                           {}]],
           'story_1422_RingFinger_FauvismeDocent_WolfAppearance': [['story_1422_RingFinger_FauvismeDocent_WolfAppearance',
                                                                    '1422_RingFinger_FauvismeDocent_WolfAppearance',
                                                                    'SD_Enemy/1422_RingFinger_FauvismeDocent_WolfAppearance.prefab',
                                                                    '1422',
                                                                    6,
                                                                    0,
                                                                    {'BattleSpeechBubbleDlg-twth.json': {'9SV-EVENT1-BOSS-01': 1,
                                                                                                         '9SV-EVENT1-BOSS-02': 1,
                                                                                                         '9SV-EVENT1-BOSS-03': 1,
                                                                                                         '9SV-EVENT1-BOSS-07': 1,
                                                                                                         '9SV-EVENT1-BOSS-08': 1,
                                                                                                         '9SV-EVENT1-BOSS-09_BLACKBEAST': 1}}],
                                                                   ['story_1423_RingFinger_FauvismeDocent_Wolf2pAppearance',
                                                                    '1423_RingFinger_FauvismeDocent_Wolf2pAppearance',
                                                                    'SD_Enemy/1423_RingFinger_FauvismeDocent_Wolf2pAppearance.prefab',
                                                                    '1423',
                                                                    0,
                                                                    0,
                                                                    {}]],
           'story_1450_Distorted_ChoiAppearance': [['story_1450_Distorted_ChoiAppearance',
                                                    '1450_Distorted_ChoiAppearance',
                                                    'SD_Abnormality/1450_Distorted_ChoiAppearance.prefab',
                                                    '1450',
                                                    6,
                                                    0,
                                                    {'BattleSpeechBubbleDlg-exme.json': {'952SV-001': 1,
                                                                                         '952SV-002': 1,
                                                                                         '952SV-004': 1,
                                                                                         '952SV-005': 1,
                                                                                         '952SV-006': 1,
                                                                                         '952SV-007': 1}}]],
           'story_1450_Distorted_ChoiAppearance2p': [['story_1450_Distorted_ChoiAppearance2p',
                                                      '1450_Distorted_ChoiAppearance2p',
                                                      'SD_Enemy/1450_Distorted_ChoiAppearance2p.prefab',
                                                      '1450',
                                                      6,
                                                      0,
                                                      {'BattleSpeechBubbleDlg-exme.json': {'952SV-001': 1,
                                                                                           '952SV-002': 1,
                                                                                           '952SV-004': 1,
                                                                                           '952SV-005': 1,
                                                                                           '952SV-006': 1,
                                                                                           '952SV-007': 1}}]],
           'story_1465_LaNoirContemporaryAppearance': [['story_1465_LaNoirContemporaryAppearance',
                                                        '1465_LaNoirContemporaryAppearance',
                                                        'SD_Enemy/1465_LaNoirContemporaryAppearance.prefab',
                                                        '1465',
                                                        4,
                                                        0,
                                                        {'BattleSpeechBubbleDlg-a1c10p1.json': {'10SV-157': 1,
                                                                                                '10SV-158': 1,
                                                                                                '10SV-159': 1,
                                                                                                '10SV-160': 1}}]],
           'story_1466_LaRougeHighdomesticAppearance': [['story_1466_LaRougeHighdomesticAppearance',
                                                         '1466_LaRougeHighdomesticAppearance',
                                                         'SD_Enemy/1466_LaRougeHighdomesticAppearance.prefab',
                                                         '1466',
                                                         5,
                                                         0,
                                                         {'BattleSpeechBubbleDlg-a1c10p1.json': {'10SV-145': 1,
                                                                                                 '10SV-146': 1,
                                                                                                 '10SV-147': 1,
                                                                                                 '10SV-147-01': 1,
                                                                                                 '10SV-148': 1}}]],
           'story_1474_B1SabsalPuppetAppearance': [['story_1474_B1SabsalPuppetAppearance',
                                                    '1474_B1SabsalPuppetAppearance',
                                                    'SD_Enemy/1474_B1SabsalPuppetAppearance.prefab',
                                                    '1474',
                                                    14,
                                                    0,
                                                    {'BattleSpeechBubbleDlg-a1c10p1.json': {'10SV-004': 1,
                                                                                            '10SV-005': 1,
                                                                                            '10SV-006': 1,
                                                                                            '10SV-007': 1,
                                                                                            '10SV-008_a': 1,
                                                                                            '10SV-009': 1,
                                                                                            '10SV-010': 1,
                                                                                            '10SV-011': 1}}]],
           'story_1482_4F_LeNoir_Shoes_AAppearance': [['story_1482_4F_LeNoir_Shoes_AAppearance',
                                                       '1482_4F_LeNoir_Shoes_AAppearance',
                                                       'SD_Enemy/1482_4F_LeNoir_Shoes_AAppearance.prefab',
                                                       '1482',
                                                       3,
                                                       0,
                                                       {'BattleSpeechBubbleDlg-a1c10p1.json': {'10SV-161': 1,
                                                                                               '10SV-162': 1,
                                                                                               '10SV-163': 1}}]],
           'story_1483_4F_LeNoir_Shoes_BAppearance': [['story_1483_4F_LeNoir_Shoes_BAppearance',
                                                       '1483_4F_LeNoir_Shoes_BAppearance',
                                                       'SD_Enemy/1483_4F_LeNoir_Shoes_BAppearance.prefab',
                                                       '1483',
                                                       3,
                                                       0,
                                                       {'BattleSpeechBubbleDlg-a1c10p1.json': {'10SV-164': 1,
                                                                                               '10SV-165': 1,
                                                                                               '10SV-166': 1}}]],
           'story_1484_Buffet_ImmatureAppearance': [['story_1484_Buffet_ImmatureAppearance',
                                                     '1484_Buffet_ImmatureAppearance',
                                                     'SD_Abnormality/1484_Buffet_ImmatureAppearance.prefab',
                                                     '1484',
                                                     17,
                                                     0,
                                                     {'BattleSpeechBubbleDlg-a1c10p1.json': {'10SV-024-01': 1,
                                                                                             '10SV-026': 1,
                                                                                             '10SV-029': 1,
                                                                                             '10SV-031': 1,
                                                                                             '10SV-032': 1,
                                                                                             '10SV-034': 1,
                                                                                             '10SV-036-01': 1}}]],
           'story_1485_WarderAppearance': [['story_1485_WarderAppearance',
                                            '1485_WarderAppearance',
                                            'SD_Abnormality/1485_WarderAppearance.prefab',
                                            '1485',
                                            24,
                                            0,
                                            {'BattleSpeechBubbleDlg-a1c10p3.json': {'10SV-119': 1,
                                                                                    '10SV-120_A': 1,
                                                                                    '10SV-120_B': 1,
                                                                                    '10SV-121': 1,
                                                                                    '10SV-122': 1,
                                                                                    '10SV-123': 1,
                                                                                    '10SV-124': 1,
                                                                                    '10SV-126': 1,
                                                                                    '10SV-127': 1,
                                                                                    '10SV-130': 1,
                                                                                    '10SV-131': 1,
                                                                                    '10SV-132': 1,
                                                                                    '10SV-133': 1,
                                                                                    '10SV-134': 1,
                                                                                    '10SV-135': 1,
                                                                                    '10SV-136': 1,
                                                                                    '10SV-137_a': 1,
                                                                                    '10SV-137_b': 1,
                                                                                    '10SV-138': 1,
                                                                                    '10SV-139': 1,
                                                                                    '10SV-142': 1,
                                                                                    '10SV-143_a': 1,
                                                                                    '10SV-143_b': 1,
                                                                                    '10SV-144': 1}}]],
           'story_1486_Warder_2pAppearance': [['story_1486_Warder_2pAppearance',
                                               '1486_Warder_2pAppearance',
                                               'SD_Abnormality/1486_Warder_2pAppearance.prefab',
                                               '1486',
                                               4,
                                               0,
                                               {'BattleSpeechBubbleDlg-a1c10p3.json': {'10SV-128_A': 1,
                                                                                       '10SV-128_B': 1,
                                                                                       '10SV-128_C': 1,
                                                                                       '10SV-129_A': 1}}]],
           'story_1487_Warder_3pAppearance': [['story_1487_Warder_3pAppearance',
                                               '1487_Warder_3pAppearance',
                                               'SD_Abnormality/1487_Warder_3pAppearance.prefab',
                                               '1487',
                                               3,
                                               0,
                                               {'BattleSpeechBubbleDlg-a1c10p3.json': {'10SV-137_c': 1,
                                                                                       '10SV-140': 1,
                                                                                       '10SV-141': 1}}]],
           'story_1488_B3_ControllerAppearance': [['story_1488_B3_ControllerAppearance',
                                                   '1488_B3_ControllerAppearance',
                                                   'SD_Abnormality/1488_B3_ControllerAppearance.prefab',
                                                   '1488',
                                                   6,
                                                   0,
                                                   {'BattleSpeechBubbleDlg-a1c10p2.json': {'10SV-101': 1,
                                                                                           '10SV-103': 1,
                                                                                           '10SV-104': 1,
                                                                                           '10SV-105': 1,
                                                                                           '10SV-106': 1,
                                                                                           '10SV-107': 1}}]],
           'story_1495_3F_ScissorsAppearance': [['story_1495_3F_ScissorsAppearance',
                                                 '1495_3F_ScissorsAppearance',
                                                 'SD_Enemy/1495_3F_ScissorsAppearance.prefab',
                                                 '1495',
                                                 25,
                                                 0,
                                                 {'BattleSpeechBubbleDlg-a1c10p2.json': {'10SV-150-01': 1,
                                                                                         '10SV-150-02': 1,
                                                                                         '10SV-150-03': 1,
                                                                                         '10SV-151-02': 1,
                                                                                         '10SV-151-03': 1,
                                                                                         '10SV-151-04': 1,
                                                                                         '10SV-152_a-01': 1,
                                                                                         '10SV-152_a-02': 1,
                                                                                         '10SV-153_b-04': 1,
                                                                                         '10SV-153_b-05': 1,
                                                                                         '10SV-154': 1,
                                                                                         '10SV-155': 1}}]],
           'story_1496_B2_Needle_KingAppearance': [['story_1496_B2_Needle_KingAppearance',
                                                    '1496_B2_Needle_KingAppearance',
                                                    'SD_Enemy/1496_B2_Needle_KingAppearance.prefab',
                                                    '1496',
                                                    9,
                                                    0,
                                                    {'BattleSpeechBubbleDlg-a1c10p1.json': {'10SV-090': 1,
                                                                                            '10SV-091': 1,
                                                                                            '10SV-092': 1,
                                                                                            '10SV-093': 1,
                                                                                            '10SV-095': 1,
                                                                                            '10SV-096': 1,
                                                                                            '10SV-097': 1,
                                                                                            '10SV-098': 1,
                                                                                            '10SV-099': 1}}]],
           'story_1503_BlackThreadAppearance': [['story_1503_BlackThreadAppearance',
                                                 '1503_BlackThreadAppearance',
                                                 'SD_Abnormality/1503_BlackThreadAppearance.prefab',
                                                 '1503',
                                                 18,
                                                 0,
                                                 {}]],
           'story_1506_5F_LeNoir_CaptainAppearance': [['story_1506_5F_LeNoir_CaptainAppearance',
                                                       '1506_5F_LeNoir_CaptainAppearance',
                                                       'SD_Abnormality/1506_5F_LeNoir_CaptainAppearance.prefab',
                                                       '1506',
                                                       13,
                                                       0,
                                                       {'BattleSpeechBubbleDlg-a1c10p2.json': {'10SV-108': 1,
                                                                                               '10SV-109': 1,
                                                                                               '10SV-110': 1,
                                                                                               '10SV-111': 1,
                                                                                               '10SV-112': 1,
                                                                                               '10SV-113': 1,
                                                                                               '10SV-114_A': 1,
                                                                                               '10SV-114_B': 1,
                                                                                               '10SV-115': 1,
                                                                                               '10SV-116': 1,
                                                                                               '10SV-117_A': 1,
                                                                                               '10SV-117_B': 1,
                                                                                               '10SV-118': 1}}]],
           'story_1517_Buffet_PerfectAppearance': [['story_1517_Buffet_PerfectAppearance',
                                                    '1517_Buffet_PerfectAppearance',
                                                    'SD_Abnormality/1517_Buffet_PerfectAppearance.prefab',
                                                    '1517',
                                                    17,
                                                    0,
                                                    {'BattleSpeechBubbleDlg-a1c10p3.json': {'10SV-051_1': 1,
                                                                                            '10SV-051_2': 1,
                                                                                            '10SV-052_1': 1,
                                                                                            '10SV-053_2': 1,
                                                                                            '10SV-054': 1,
                                                                                            '10SV-056_1': 1,
                                                                                            '10SV-056_2': 1,
                                                                                            '10SV-056_3': 1,
                                                                                            '10SV-057_1': 1,
                                                                                            '10SV-057_2': 1,
                                                                                            '10SV-059': 1,
                                                                                            '10SV-066': 1,
                                                                                            '10SV-067': 1,
                                                                                            '10SV-067-01': 1}}]],
           'story_1522_JeanneAppearance': [['story_1522_JeanneAppearance',
                                            '1522_JeanneAppearance',
                                            'SD_Abnormality/1522_JeanneAppearance.prefab',
                                            '1522',
                                            17,
                                            3,
                                            {'BattleSpeechBubbleDlg-a1c10p3.json': {'10SV-073': 1,
                                                                                    '10SV-073-01': 0,
                                                                                    '10SV-073-02': 0,
                                                                                    '10SV-076_a': 1,
                                                                                    '10SV-076_a-01': 1,
                                                                                    '10SV-076_a-02': 1,
                                                                                    '10SV-076_b': 1,
                                                                                    '10SV-076_b-01': 1,
                                                                                    '10SV-076_b-02': 1,
                                                                                    '10SV-083': 1,
                                                                                    '10SV-084': 1,
                                                                                    '10SV-089': 1}}]],
           'story_1523_Jeanne2pAppearance': [['story_1523_Jeanne2pAppearance',
                                              '1523_Jeanne2pAppearance',
                                              'SD_Abnormality/1523_Jeanne2pAppearance.prefab',
                                              '1523',
                                              3,
                                              3,
                                              {}]],
           'story_1524_Jeanne3pAppearance': [['story_1524_Jeanne3pAppearance',
                                              '1524_Jeanne3pAppearance',
                                              'SD_Abnormality/1524_Jeanne3pAppearance.prefab',
                                              '1524',
                                              3,
                                              0,
                                              {'BattleSpeechBubbleDlg-a1c10p3.json': {'10SV-087': 1,
                                                                                      '10SV-087-01': 1,
                                                                                      '10SV-087-02': 1}}]],
           'story_1580_SalvadorAppearance': [['story_1580_SalvadorAppearance',
                                              '1580_SalvadorAppearance',
                                              'SD_Abnormality/1580_SalvadorAppearance.prefab',
                                              '1580',
                                              20,
                                              0,
                                              {'BattleSpeechBubbleDlg-walpu10.json': {'85SV-014': 1, '85SV-015': 1}}]],
           'story_1581_YunaAppearance': [['story_1581_YunaAppearance',
                                          '1581_YunaAppearance',
                                          'SD_Abnormality/1581_YunaAppearance.prefab',
                                          '1581',
                                          13,
                                          0,
                                          {'BattleSpeechBubbleDlg-walpu10.json': {'85SV-023': 1,
                                                                                  '85SV-024_2': 1,
                                                                                  '85SV-024_3': 1}}]],
           'story_1582_PhilipAppearance': [['story_1582_PhilipAppearance',
                                            '1582_PhilipAppearance',
                                            'SD_Abnormality/1582_PhilipAppearance.prefab',
                                            '1582',
                                            5,
                                            0,
                                            {'BattleSpeechBubbleDlg-walpu10.json': {'85SV-031': 1, '85SV-036': 1}}]],
           'story_1583_OscarAppearance': [['story_1583_OscarAppearance',
                                           '1583_OscarAppearance',
                                           'SD_Abnormality/1583_OscarAppearance.prefab',
                                           '1583',
                                           12,
                                           0,
                                           {'BattleSpeechBubbleDlg-walpu10.json': {'85SV-046_6': 1,
                                                                                   '85SV-048_3-01': 1,
                                                                                   '85SV-048_6': 1}}]],
           'story_1584_PamelyAppearance': [['story_1584_PamelyAppearance',
                                            '1584_PamelyAppearance',
                                            'SD_Abnormality/1584_PamelyAppearance.prefab',
                                            '1584',
                                            8,
                                            2,
                                            {'BattleSpeechBubbleDlg-walpu10.json': {'85SV-055': 1}}]],
           'story_1585_PamelaAppearance': [['story_1585_PamelaAppearance',
                                            '1585_PamelaAppearance',
                                            'SD_Abnormality/1585_PamelaAppearance.prefab',
                                            '1585',
                                            6,
                                            2,
                                            {'BattleSpeechBubbleDlg-walpu10.json': {'85SV-064': 1, '85SV-066': 1}}]],
           'story_1587_Philip_AwakenAppearance': [['story_1587_Philip_AwakenAppearance',
                                                   '1587_Philip_AwakenAppearance',
                                                   'SD_Abnormality/1587_Philip_AwakenAppearance.prefab',
                                                   '1587',
                                                   3,
                                                   0,
                                                   {'BattleSpeechBubbleDlg-walpu10.json': {'85SV-041': 1}}]],
           'story_30501_Meursault_KimSatGatAwakenAppearance': [['story_30501_Meursault_KimSatGatAwakenAppearance',
                                                                '30501_Meursault_KimSatGatAwakenAppearance',
                                                                'SD_Personality/30501_Meursault_KimSatGatAwakenAppearance.prefab',
                                                                '30501',
                                                                18,
                                                                0,
                                                                {'BattleSpeechBubbleDlg.json': {'battle_break_30501_1': 1,
                                                                                                'battle_dead_30501_1': 1,
                                                                                                'battle_endcommand_30501_1': 1,
                                                                                                'battle_kill_30501_1': 1,
                                                                                                'battle_s3_30501_1': 1,
                                                                                                'battle_s3_30501_2': 1,
                                                                                                'battle_select_30501_1': 1}}]],
           'story_400002_LindaiyuAppearance': [['story_400002_LindaiyuAppearance',
                                                '400002_LindaiyuAppearance',
                                                'SD_Personality/400002_LindaiyuAppearance.prefab',
                                                '400002',
                                                4,
                                                0,
                                                {}]],
           'story_400003_QueenOfHatred': [['story_400003_QueenOfHatred',
                                           '400003_QueenOfHatred',
                                           'SD_Personality/400003_QueenOfHatred.prefab',
                                           '400003',
                                           11,
                                           0,
                                           {'BattleSpeechBubbleDlg.json': {'6SV-019-003': 1,
                                                                           '6SV-019-004': 1,
                                                                           '6SV-020-001': 1,
                                                                           '6SV-023': 1,
                                                                           '6SV-024': 1,
                                                                           '6SV-025': 1,
                                                                           '6SV-026': 1}}]],
           'story_400005_Jiashichun_CultivationAppearance': [['story_400005_Jiashichun_CultivationAppearance',
                                                              '400005_Jiashichun_CultivationAppearance',
                                                              'SD_Personality/400005_Jiashichun_CultivationAppearance.prefab',
                                                              '400005',
                                                              23,
                                                              0,
                                                              {'BattleSpeechBubbleDlg_Cultivation.json': {'battle_react_400005_1': 1,
                                                                                                          'battle_react_400005_10': 1,
                                                                                                          'battle_react_400005_101': 1,
                                                                                                          'battle_react_400005_102': 1,
                                                                                                          'battle_react_400005_11': 1,
                                                                                                          'battle_react_400005_2': 1,
                                                                                                          'battle_react_400005_201': 1,
                                                                                                          'battle_react_400005_202': 1,
                                                                                                          'battle_react_400005_3': 1,
                                                                                                          'battle_react_400005_301': 1,
                                                                                                          'battle_react_400005_302': 1,
                                                                                                          'battle_react_400005_303': 1,
                                                                                                          'battle_react_400005_304': 1,
                                                                                                          'battle_react_400005_305': 1,
                                                                                                          'battle_react_400005_4': 1,
                                                                                                          'battle_react_400005_401': 1,
                                                                                                          'battle_react_400005_402': 1,
                                                                                                          'battle_react_400005_5': 1,
                                                                                                          'battle_react_400005_501': 1,
                                                                                                          'battle_react_400005_6': 1,
                                                                                                          'battle_react_400005_7': 1,
                                                                                                          'battle_react_400005_8': 1,
                                                                                                          'battle_react_400005_9': 1}}]],
           'story_400006_VespaAppearance': [['story_400006_VespaAppearance',
                                             '400006_VespaAppearance',
                                             'SD_Personality/400006_VespaAppearance.prefab',
                                             '400006',
                                             23,
                                             0,
                                             {'BattleSpeechBubbleDlg-a1c9p2.json': {'9SV-BAT1-01': 1,
                                                                                    '9SV-BAT1-02': 1,
                                                                                    '9SV-BAT1-04_2': 1,
                                                                                    '9SV-BAT1-06_2-01': 1},
                                              'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT1-BR3-3': 1,
                                                                                    '9SV-BAT1-BR3-5': 1,
                                                                                    '9SV-BAT1-BR4-5-01': 1}}]],
           'story_400007_LCE_AlyssaAppearance': [['story_400007_LCE_AlyssaAppearance',
                                                  '400007_LCE_AlyssaAppearance',
                                                  'SD_Personality/400007_LCE_AlyssaAppearance.prefab',
                                                  '400007',
                                                  8,
                                                  1,
                                                  {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT11-03': 1,
                                                                                         '9SV-BAT11-04-1': 1,
                                                                                         '9SV-BAT11-04-2': 1,
                                                                                         '9SV-BAT11-05': 1}}]],
           'story_400008_LCE_HoheheimAppearance': [['story_400008_LCE_HoheheimAppearance',
                                                    '400008_LCE_HoheheimAppearance',
                                                    'SD_Personality/400008_LCE_HoheheimAppearance.prefab',
                                                    '400008',
                                                    10,
                                                    0,
                                                    {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT5-01': 1,
                                                                                           '9SV-BAT5-04': 1,
                                                                                           '9SV-BAT5-05': 1}}]],
           'story_400010_MosesAppearance': [['story_400010_MosesAppearance',
                                             '400010_MosesAppearance',
                                             'SD_Personality/400010_MosesAppearance.prefab',
                                             '400010',
                                             15,
                                             0,
                                             {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT1-12': 1,
                                                                                    '9SV-BAT2-03': 1,
                                                                                    '9SV-BAT2-04': 1,
                                                                                    '9SV-BAT6-07': 1}}]],
           'story_400011_EzraAppearance': [['story_400011_EzraAppearance',
                                            '400011_EzraAppearance',
                                            'SD_Personality/400011_EzraAppearance.prefab',
                                            '400011',
                                            16,
                                            0,
                                            {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT6-BR1-3': 1,
                                                                                   '9SV-BAT6-BR2-2': 1,
                                                                                   '9SV-BAT6-BR3-3': 1,
                                                                                   '9SV-BAT6-BR3-7': 1,
                                                                                   '9SV-BAT6-BR3-8': 1}}]],
           'story_400012_VergiliusAppearance': [['story_400012_VergiliusAppearance',
                                                 '400012_VergiliusAppearance',
                                                 'SD_Personality/400012_VergiliusAppearance.prefab',
                                                 '400012',
                                                 5,
                                                 0,
                                                 {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT10-04-1': 1,
                                                                                        '9SV-BAT10-04-2': 1,
                                                                                        '9SV-BAT10-04-3': 1,
                                                                                        '9SV-BAT10-05-1': 1,
                                                                                        '9SV-BAT8-14-2': 1}}]],
           'story_400012_Vergilius_EgoAppearance': [['story_400012_Vergilius_EgoAppearance',
                                                     '400012_Vergilius_EgoAppearance',
                                                     'SD_Personality/400012_Vergilius_EgoAppearance.prefab',
                                                     '400012',
                                                     5,
                                                     0,
                                                     {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT10-04-1': 1,
                                                                                            '9SV-BAT10-04-2': 1,
                                                                                            '9SV-BAT10-04-3': 1,
                                                                                            '9SV-BAT10-05-1': 1,
                                                                                            '9SV-BAT8-14-2': 1}}]],
           'story_400013_Sinclair_FutureAppearance': [['story_400013_Sinclair_FutureAppearance',
                                                       '400013_Sinclair_FutureAppearance',
                                                       'SD_Personality/400013_Sinclair_FutureAppearance.prefab',
                                                       '400013',
                                                       21,
                                                       0,
                                                       {'BattleSpeechBubbleDlg-a1c9p3.json': {'9SV-BAT12-04-1': 1,
                                                                                              '9SV-BAT12-04-2': 1,
                                                                                              '9SV-BAT12-04-3': 1,
                                                                                              '9SV-BAT12-04-4': 1,
                                                                                              '9SV-BAT12-05-1': 1,
                                                                                              '9SV-BAT12-05-2': 1,
                                                                                              '9SV-BAT12-05-2-01': 1,
                                                                                              '9SV-BAT12-05-3': 1,
                                                                                              '9SV-BAT12-BR3-7': 1}}]],
           'story_400025_YiSang_KidAppearance': [['story_400025_YiSang_KidAppearance',
                                                  '400025_YiSang_KidAppearance',
                                                  'SD_Personality/400025_YiSang_KidAppearance.prefab',
                                                  '400025',
                                                  15,
                                                  0,
                                                  {'BattleSpeechBubbleDlg.json': {'battle_s3_400025_1': 1}}]],
           'story_400026_Faust_KidAppearance': [['story_400026_Faust_KidAppearance',
                                                 '400026_Faust_KidAppearance',
                                                 'SD_Personality/400026_Faust_KidAppearance.prefab',
                                                 '400026',
                                                 11,
                                                 0,
                                                 {'BattleSpeechBubbleDlg.json': {'battle_s3_400026_1': 1}}]],
           'story_400027_Donquixote_KidAppearance': [['story_400027_Donquixote_KidAppearance',
                                                      '400027_Donquixote_KidAppearance',
                                                      'SD_Personality/400027_Donquixote_KidAppearance.prefab',
                                                      '400027',
                                                      5,
                                                      0,
                                                      {'BattleSpeechBubbleDlg.json': {'battle_s3_400027_1': 1}}]],
           'story_400028_Ryoshu_KidAppearance': [['story_400028_Ryoshu_KidAppearance',
                                                  '400028_Ryoshu_KidAppearance',
                                                  'SD_Personality/400028_Ryoshu_KidAppearance.prefab',
                                                  '400028',
                                                  11,
                                                  0,
                                                  {'BattleSpeechBubbleDlg.json': {'battle_s3_400028_1': 1}}]],
           'story_400029_Meursault_KidAppearance': [['story_400029_Meursault_KidAppearance',
                                                     '400029_Meursault_KidAppearance',
                                                     'SD_Personality/400029_Meursault_KidAppearance.prefab',
                                                     '400029',
                                                     13,
                                                     0,
                                                     {'BattleSpeechBubbleDlg.json': {'battle_s3_400029_1': 1}}]],
           'story_400030_Honglu_KidAppearance': [['story_400030_Honglu_KidAppearance',
                                                  '400030_Honglu_KidAppearance',
                                                  'SD_Personality/400030_Honglu_KidAppearance.prefab',
                                                  '400030',
                                                  10,
                                                  0,
                                                  {'BattleSpeechBubbleDlg.json': {'battle_s3_400030_1': 1}}]],
           'story_400031_Heathcliff_KidAppearance': [['story_400031_Heathcliff_KidAppearance',
                                                      '400031_Heathcliff_KidAppearance',
                                                      'SD_Personality/400031_Heathcliff_KidAppearance.prefab',
                                                      '400031',
                                                      18,
                                                      0,
                                                      {'BattleSpeechBubbleDlg.json': {'battle_s3_400031_1': 1}}]],
           'story_400032_Ishmael_KidAppearance': [['story_400032_Ishmael_KidAppearance',
                                                   '400032_Ishmael_KidAppearance',
                                                   'SD_Personality/400032_Ishmael_KidAppearance.prefab',
                                                   '400032',
                                                   11,
                                                   0,
                                                   {'BattleSpeechBubbleDlg.json': {'battle_s3_400032_1': 1}}]],
           'story_400033_Rodion_KidAppearance': [['story_400033_Rodion_KidAppearance',
                                                  '400033_Rodion_KidAppearance',
                                                  'SD_Personality/400033_Rodion_KidAppearance.prefab',
                                                  '400033',
                                                  7,
                                                  0,
                                                  {'BattleSpeechBubbleDlg.json': {'battle_s3_400033_1': 1}}]],
           'story_400034_Sinclair_KidAppearance': [['story_400034_Sinclair_KidAppearance',
                                                    '400034_Sinclair_KidAppearance',
                                                    'SD_Personality/400034_Sinclair_KidAppearance.prefab',
                                                    '400034',
                                                    15,
                                                    0,
                                                    {'BattleSpeechBubbleDlg.json': {'battle_s3_400034_1': 1}}]],
           'story_400035_Outis_KidAppearance': [['story_400035_Outis_KidAppearance',
                                                 '400035_Outis_KidAppearance',
                                                 'SD_Personality/400035_Outis_KidAppearance.prefab',
                                                 '400035',
                                                 13,
                                                 0,
                                                 {'BattleSpeechBubbleDlg.json': {'battle_s3_400035_1': 1}}]],
           'story_400036_Gregor_KidAppearance': [['story_400036_Gregor_KidAppearance',
                                                  '400036_Gregor_KidAppearance',
                                                  'SD_Personality/400036_Gregor_KidAppearance.prefab',
                                                  '400036',
                                                  12,
                                                  0,
                                                  {'BattleSpeechBubbleDlg.json': {'battle_s3_400036_1': 1}}]],
           'story_400037_MiddleFinger_discipleAllyAppearance': [['story_400037_MiddleFinger_discipleAllyAppearance',
                                                                 '400037_MiddleFinger_discipleAllyAppearance',
                                                                 'SD_Personality/400037_MiddleFinger_discipleAllyAppearance.prefab',
                                                                 '400037',
                                                                 19,
                                                                 0,
                                                                 {'BattleSpeechBubbleDlg-twth.json': {'9SV-051-03': 1,
                                                                                                      '9SV-051-04': 1,
                                                                                                      '9SV-051-05': 1,
                                                                                                      '9SV-051-06': 1}}]],
           'story_400040_LCD_KimSatGatAppearance': [['story_400040_LCD_KimSatGatAppearance',
                                                     '400040_LCD_KimSatGatAppearance',
                                                     'SD_Personality/400040_LCD_KimSatGatAppearance.prefab',
                                                     '400040',
                                                     3,
                                                     0,
                                                     {'BattleSpeechBubbleDlg-exme.json': {'952SV-101': 1,
                                                                                          '952SV-102': 1,
                                                                                          '952SV-105': 1}}]],
           'story_400041_LittleBuffeAppearance': [['story_400041_LittleBuffeAppearance',
                                                   '400041_LittleBuffeAppearance',
                                                   'SD_Personality/400041_LittleBuffeAppearance.prefab',
                                                   '400041',
                                                   18,
                                                   0,
                                                   {'BattleSpeechBubbleDlg-a1c10p2.json': {'10SV-038_a_1': 1,
                                                                                           '10SV-038_a_2': 1,
                                                                                           '10SV-039_2': 1,
                                                                                           '10SV-040': 1,
                                                                                           '10SV-041': 1,
                                                                                           '10SV-044_a_1': 1,
                                                                                           '10SV-044_a_2': 1,
                                                                                           '10SV-044_a_3': 1,
                                                                                           '10SV-044_b_1': 1,
                                                                                           '10SV-044_b_2': 1,
                                                                                           '10SV-044_b_3': 1,
                                                                                           '10SV-046': 1,
                                                                                           '10SV-047': 1,
                                                                                           '10SV-048': 1,
                                                                                           '10SV-049': 1}}]],
           'story_400041_LittleBuffe_2pAppearance': [['story_400041_LittleBuffe_2pAppearance',
                                                      '400041_LittleBuffe_2pAppearance',
                                                      'SD_Personality/400041_LittleBuffe_2pAppearance.prefab',
                                                      '400041',
                                                      18,
                                                      0,
                                                      {'BattleSpeechBubbleDlg-a1c10p2.json': {'10SV-038_a_1': 1,
                                                                                              '10SV-038_a_2': 1,
                                                                                              '10SV-039_2': 1,
                                                                                              '10SV-040': 1,
                                                                                              '10SV-041': 1,
                                                                                              '10SV-044_a_1': 1,
                                                                                              '10SV-044_a_2': 1,
                                                                                              '10SV-044_a_3': 1,
                                                                                              '10SV-044_b_1': 1,
                                                                                              '10SV-044_b_2': 1,
                                                                                              '10SV-044_b_3': 1,
                                                                                              '10SV-046': 1,
                                                                                              '10SV-047': 1,
                                                                                              '10SV-048': 1,
                                                                                              '10SV-049': 1}}]],
           'story_400041_LittleBuffe_3pAppearance': [['story_400041_LittleBuffe_3pAppearance',
                                                      '400041_LittleBuffe_3pAppearance',
                                                      'SD_Personality/400041_LittleBuffe_3pAppearance.prefab',
                                                      '400041',
                                                      18,
                                                      0,
                                                      {'BattleSpeechBubbleDlg-a1c10p2.json': {'10SV-038_a_1': 1,
                                                                                              '10SV-038_a_2': 1,
                                                                                              '10SV-039_2': 1,
                                                                                              '10SV-040': 1,
                                                                                              '10SV-041': 1,
                                                                                              '10SV-044_a_1': 1,
                                                                                              '10SV-044_a_2': 1,
                                                                                              '10SV-044_a_3': 1,
                                                                                              '10SV-044_b_1': 1,
                                                                                              '10SV-044_b_2': 1,
                                                                                              '10SV-044_b_3': 1,
                                                                                              '10SV-046': 1,
                                                                                              '10SV-047': 1,
                                                                                              '10SV-048': 1,
                                                                                              '10SV-049': 1}}]],
           'story_40501_Meursault_KimSatGatBeforeAppearance': [['story_40501_Meursault_KimSatGatBeforeAppearance',
                                                                '40501_Meursault_KimSatGatBeforeAppearance',
                                                                'SD_Personality/40501_Meursault_KimSatGatBeforeAppearance.prefab',
                                                                '40501',
                                                                0,
                                                                4,
                                                                {}]],
           'story_8099_MiddleFinger_RicardoAppearance': [['story_8099_MiddleFinger_RicardoAppearance',
                                                          '8099_MiddleFinger_RicardoAppearance',
                                                          'SD_Enemy/8099_MiddleFinger_RicardoAppearance.prefab',
                                                          '8099',
                                                          24,
                                                          0,
                                                          {'BattleSpeechBubbleDlg.json': {'7SV-BV-023-1': 1,
                                                                                          '7SV-BV-024-2': 1,
                                                                                          '7SV-BV-024-3': 1,
                                                                                          'battle_8099_s2_2-01': 1,
                                                                                          'battle_8099_s2_2-02': 1}}]],
           'story_8099_MiddleFinger_Ricardo_2Appearance': [['story_8099_MiddleFinger_Ricardo_2Appearance',
                                                            '8099_MiddleFinger_Ricardo_2Appearance',
                                                            'SD_Enemy/8099_MiddleFinger_Ricardo_2Appearance.prefab',
                                                            '8099',
                                                            24,
                                                            0,
                                                            {'BattleSpeechBubbleDlg.json': {'7SV-BV-023-1': 1,
                                                                                            '7SV-BV-024-2': 1,
                                                                                            '7SV-BV-024-3': 1,
                                                                                            'battle_8099_s2_2-01': 1,
                                                                                            'battle_8099_s2_2-02': 1}}]],
           'story_8105_AhabAppearance': [['story_8105_AhabAppearance',
                                          '8105_AhabAppearance',
                                          'SD_Enemy/8105_AhabAppearance.prefab',
                                          '8105',
                                          47,
                                          1,
                                          {}]],
           'story_8106_Ahab_AwakenAppearance': [['story_8106_Ahab_AwakenAppearance',
                                                 '8106_Ahab_AwakenAppearance',
                                                 'SD_Enemy/8106_Ahab_AwakenAppearance.prefab',
                                                 '8106',
                                                 30,
                                                 3,
                                                 {'BattleSpeechBubbleDlg.json': {'battle_order_attack_8106_1': 1,
                                                                                 'battle_order_attack_8106_1-01': 1,
                                                                                 'battle_order_attack_8106_1-02': 1,
                                                                                 'battle_order_defence_8106_1': 1,
                                                                                 'battle_order_defence_8106_1-01': 1,
                                                                                 'battle_order_defence_8106_1-02': 1}}]],
           'story_8106_MobiDick_HeartAppearance': [['story_8106_MobiDick_HeartAppearance',
                                                    '8106_MobiDick_HeartAppearance',
                                                    'SD_Enemy/8106_MobiDick_HeartAppearance.prefab',
                                                    '8106',
                                                    30,
                                                    3,
                                                    {'BattleSpeechBubbleDlg.json': {'battle_order_attack_8106_1': 1,
                                                                                    'battle_order_attack_8106_1-01': 1,
                                                                                    'battle_order_attack_8106_1-02': 1,
                                                                                    'battle_order_defence_8106_1': 1,
                                                                                    'battle_order_defence_8106_1-01': 1,
                                                                                    'battle_order_defence_8106_1-02': 1}}]],
           'story_8113_SantaOgreAppearance': [['story_8113_SantaOgreAppearance',
                                               '8113_SantaOgreAppearance',
                                               'SD_Abnormality/8113_SantaOgreAppearance.prefab',
                                               '8113',
                                               8,
                                               0,
                                               {'BattleSpeechBubbleDlg.json': {'5SV-001': 1}}]],
           'story_8153_KimSatGat_ErodeAppearance': [['story_8153_KimSatGat_ErodeAppearance',
                                                     '8153_KimSatGat_ErodeAppearance',
                                                     'SD_Enemy/8153_KimSatGat_ErodeAppearance.prefab',
                                                     '8153',
                                                     12,
                                                     0,
                                                     {'BattleSpeechBubbleDlg.json': {'5SV-006': 1,
                                                                                     '5SV-007': 1,
                                                                                     '5SV-008': 1,
                                                                                     '5SV-009': 1,
                                                                                     '5SV-010': 1}}]],
           'story_8173_MaouHeathclif_Main2Appearance': [['story_8173_MaouHeathclif_Main2Appearance',
                                                         '8173_MaouHeathclif_Main2Appearance',
                                                         'SD_Enemy/8173_MaouHeathclif_Main2Appearance.prefab',
                                                         '8173',
                                                         70,
                                                         0,
                                                         {'BattleSpeechBubbleDlg.json': {'battle_killheath_8173_1': 1,
                                                                                         'battle_killheath_8173_1-01': 1,
                                                                                         'battle_killheath_8173_2': 1,
                                                                                         'battle_killheath_8173_3': 1,
                                                                                         'battle_s5_8173_1-01': 1}}]],
           'story_8173_MaouHeathclif_RideAppearance': [['story_8173_MaouHeathclif_RideAppearance',
                                                        '8173_MaouHeathclif_RideAppearance',
                                                        'SD_Enemy/8173_MaouHeathclif_RideAppearance.prefab',
                                                        '8173',
                                                        70,
                                                        0,
                                                        {'BattleSpeechBubbleDlg.json': {'battle_killheath_8173_1': 1,
                                                                                        'battle_killheath_8173_1-01': 1,
                                                                                        'battle_killheath_8173_2': 1,
                                                                                        'battle_killheath_8173_3': 1,
                                                                                        'battle_s5_8173_1-01': 1}}]],
           'story_8174_CathyAppearance': [['story_8174_CathyAppearance',
                                           '8174_CathyAppearance',
                                           'SD_Abnormality/8174_CathyAppearance.prefab',
                                           '8174',
                                           3,
                                           0,
                                           {}]],
           'story_8277_TimeGolemAppearance': [['story_8277_TimeGolemAppearance',
                                               '8277_TimeGolemAppearance',
                                               'SD_Abnormality/8277_TimeGolemAppearance.prefab',
                                               '8277',
                                               0,
                                               2,
                                               {}]],
           'story_8278_TimeGolemAppearance': [['story_8278_TimeGolemAppearance',
                                               '8278_TimeGolemAppearance',
                                               'SD_Abnormality/8278_TimeGolemAppearance.prefab',
                                               '8278',
                                               1,
                                               2,
                                               {'BattleSpeechBubbleDlg.json': {'6SV-007': 1}}]],
           'story_8350_CassetteAppearance': [['story_8350_CassetteAppearance',
                                              '8350_CassetteAppearance',
                                              'SD_Enemy/8350_CassetteAppearance.prefab',
                                              '8350',
                                              14,
                                              0,
                                              {'BattleSpeechBubbleDlg_mowe.json': {'6SV-010-001': 1,
                                                                                   '6SV-010-002': 1,
                                                                                   '6SV-010-003-01': 1,
                                                                                   '6SV-013-001': 1,
                                                                                   '6SV-013-002': 1}}]],
           'story_8372_Barber_NicoleAppearance': [['story_8372_Barber_NicoleAppearance',
                                                   '8372_Barber_NicoleAppearance',
                                                   'SD_Enemy/8372_Barber_NicoleAppearance.prefab',
                                                   '8372',
                                                   20,
                                                   0,
                                                   {'BattleSpeechBubbleDlg.json': {'7SV-030-01': 1,
                                                                                   '7SV-031': 1,
                                                                                   '7SV-032': 1,
                                                                                   '7SV-033': 1,
                                                                                   '7SV-034': 1,
                                                                                   '7SV-035': 1,
                                                                                   '7SV-036': 1}}]],
           'story_8378_Priest_BossAppearance': [['story_8378_Priest_BossAppearance',
                                                 '8378_Priest_BossAppearance',
                                                 'SD_Enemy/8378_Priest_BossAppearance.prefab',
                                                 '8378',
                                                 9,
                                                 0,
                                                 {'BattleSpeechBubbleDlg.json': {'7SV-094': 1,
                                                                                 '7SV-098': 1,
                                                                                 '7SV-099': 1,
                                                                                 '7SV-100': 1,
                                                                                 '7SV-101': 1}}]],
           'story_8380_SanchoAppearance': [['story_8380_SanchoAppearance',
                                            '8380_SanchoAppearance',
                                            'SD_Abnormality/8380_SanchoAppearance.prefab',
                                            '8380',
                                            24,
                                            0,
                                            {'BattleSpeechBubbleDlg.json': {'7SV-050-01': 1,
                                                                            '7SV-050-02': 1,
                                                                            '7SV-050-03': 1,
                                                                            '7SV-051-01': 1,
                                                                            '7SV-051-02-01': 1,
                                                                            '7SV-053-01': 1,
                                                                            '7SV-053-03': 1,
                                                                            '7SV-053-04': 1,
                                                                            '7SV-056': 1,
                                                                            '7SV-057': 1,
                                                                            '7SV-058': 1,
                                                                            '7SV-059': 1,
                                                                            '7SV-060': 1,
                                                                            '7SV-065': 1,
                                                                            '7SV-066': 1}}]],
           'story_8381_Dulcinea_BossAppearance': [['story_8381_Dulcinea_BossAppearance',
                                                   '8381_Dulcinea_BossAppearance',
                                                   'SD_Enemy/8381_Dulcinea_BossAppearance.prefab',
                                                   '8381',
                                                   17,
                                                   0,
                                                   {'BattleSpeechBubbleDlg.json': {'7SV-040': 1,
                                                                                   '7SV-041': 1,
                                                                                   '7SV-042': 1,
                                                                                   '7SV-043': 1,
                                                                                   '7SV-044': 1,
                                                                                   '7SV-045': 1,
                                                                                   '7SV-046': 1}}]],
           'story_8390_RealDon_1pAppearance': [['story_8390_RealDon_1pAppearance',
                                                '8390_RealDon_1pAppearance',
                                                'SD_Abnormality/8390_RealDon_1pAppearance.prefab',
                                                '8390',
                                                4,
                                                0,
                                                {'BattleSpeechBubbleDlg.json': {'7SV-086': 1,
                                                                                '7SV-087': 1,
                                                                                '7SV-088': 1}}]],
           'story_8410_RealDon_2pAppearance': [['story_8410_RealDon_2pAppearance',
                                                '8410_RealDon_2pAppearance',
                                                'SD_Abnormality/8410_RealDon_2pAppearance.prefab',
                                                '8410',
                                                12,
                                                0,
                                                {}]],
           'story_8582_Ahab_Awaken_MirrorAppearance': [['story_8582_Ahab_Awaken_MirrorAppearance',
                                                        '8582_Ahab_Awaken_MirrorAppearance',
                                                        'SD_Enemy/8582_Ahab_Awaken_MirrorAppearance.prefab',
                                                        '8582',
                                                        0,
                                                        4,
                                                        {}]],
           'story_8999_VergiliusKkomiAppearance': [['story_8999_VergiliusKkomiAppearance',
                                                    '8999_VergiliusKkomiAppearance',
                                                    'SD_Enemy/8999_VergiliusKkomiAppearance.prefab',
                                                    '8999',
                                                    6,
                                                    0,
                                                    {'BattleSpeechBubbleDlg.json': {'special_vergil_s3': 1,
                                                                                    'special_vergil_s4-01': 1}}]],
           'story_90187_Sweepers_AAppearance': [['story_90187_Sweepers_AAppearance',
                                                 '90187_Sweepers_AAppearance',
                                                 'SD_Enemy/90187_Sweepers_AAppearance.prefab',
                                                 '90187',
                                                 2,
                                                 0,
                                                 {}]],
           'story_90188_Sweepers_BAppearance': [['story_90188_Sweepers_BAppearance',
                                                 '90188_Sweepers_BAppearance',
                                                 'SD_Enemy/90188_Sweepers_BAppearance.prefab',
                                                 '90188',
                                                 3,
                                                 0,
                                                 {}]],
           'story_90189_Sweepers_CAppearance': [['story_90189_Sweepers_CAppearance',
                                                 '90189_Sweepers_CAppearance',
                                                 'SD_Enemy/90189_Sweepers_CAppearance.prefab',
                                                 '90189',
                                                 3,
                                                 0,
                                                 {}]],
           'story_90190_Sweepers_DAppearance': [['story_90190_Sweepers_DAppearance',
                                                 '90190_Sweepers_DAppearance',
                                                 'SD_Enemy/90190_Sweepers_DAppearance.prefab',
                                                 '90190',
                                                 2,
                                                 0,
                                                 {}]],
           'story_91018_CyborgFixer_Blood_SwordAppearance': [['story_91018_CyborgFixer_Blood_SwordAppearance',
                                                              '91018_CyborgFixer_Blood_SwordAppearance',
                                                              'SD_Enemy/91018_CyborgFixer_Blood_SwordAppearance.prefab',
                                                              '91018',
                                                              9,
                                                              0,
                                                              {'BattleSpeechBubbleDlg_mowe.json': {'6SV-017_2': 1,
                                                                                                   '6SV-017_2-02': 1}}]],
           'story_91020_MiddleFinger_MiddleBroAppearance': [['story_91020_MiddleFinger_MiddleBroAppearance',
                                                             '91020_MiddleFinger_MiddleBroAppearance',
                                                             'SD_Enemy/91020_MiddleFinger_MiddleBroAppearance.prefab',
                                                             '91020',
                                                             12,
                                                             0,
                                                             {'BattleSpeechBubbleDlg.json': {'7SV-BV-028_3': 1,
                                                                                             '7SV-BV-029_1': 1,
                                                                                             '7SV-BV-029_2': 1,
                                                                                             '7SV-BV-029_3': 1}}]],
           'story_91026_Sinclair_Base_TrainingAppearance': [['story_91026_Sinclair_Base_TrainingAppearance',
                                                             '91026_Sinclair_Base_TrainingAppearance',
                                                             'SD_Enemy/91026_Sinclair_Base_TrainingAppearance.prefab',
                                                             '91026',
                                                             5,
                                                             0,
                                                             {}]],
           'story_91063_Pin_AAppearance': [['story_91063_Pin_AAppearance',
                                            '91063_Pin_AAppearance',
                                            'SD_Enemy/91063_Pin_AAppearance.prefab',
                                            '91063',
                                            0,
                                            1,
                                            {}]],
           'story_91064_Pin_BAppearance': [['story_91064_Pin_BAppearance',
                                            '91064_Pin_BAppearance',
                                            'SD_Enemy/91064_Pin_BAppearance.prefab',
                                            '91064',
                                            1,
                                            2,
                                            {'BattleSpeechBubbleDlg-a1c10p1.json': {'10SV-100-02': 1}}]]}}
# One timeline can represent several outgoing forms. Scope the extra keys to
# that physical resource, never to the speaker's entire gallery.
_STAGE_CAPTIONS = {
    'story_1327_MiddleFinger_fatherAppearance':'第一至第三把剑',
    'story_1327_MiddleFinger_father_Phase4Appearance':'第四把剑',
}
_STAGE_LINES = {
    'story_1327_MiddleFinger_fatherAppearance': {
        '9SV-BAT3-06_1': (12,'第一把剑 → 第二把剑'),
        '9SV-BAT3-06_2': (12,'第二把剑 → 第三把剑'),
        '9SV-BAT3-06_2-01': (12,'第二把剑 → 第三把剑 · 镜像迷宫'),
        '9SV-BAT3-06_3': (12,'第三把剑 → 第四把剑'),
    }
}
_TRANSITION_KEYS = {k for table in _STAGE_LINES.values() for k in table}
for _look,_variants in _STAGE_LINES.items():
    _primary = _STORY_INDEX['looks'][_look][0]
    _file = 'BattleSpeechBubbleDlg-a1c9p3.json'
    for _key,(_detail,_caption) in _variants.items():
        _primary[6][_file][_key]=1
        _STORY_INDEX['contracts'][_look][3][_key]=[_detail]
_STORY_EVENTS = {}
for _identity, _stages in _STORY_INDEX['looks'].items():
    for _stage in _stages:
        for _file, _events in _stage[6].items():
            for _key in _events:
                _STORY_EVENTS.setdefault(('LLC_zh-CN/'+_file,_key),(_identity,_stage[3]))


# Track-only views reuse existing translation keys. They cannot create new sync or backup targets.
_VOICE_TRACKS = {'extra': {'story_1126_BlackHand_Mao_JaroAppearance': [['story_1126_BlackHand_Mao_JaroAppearance',
                                                        '1126_BlackHand_Mao_JaroAppearance',
                                                        'SD_Enemy/1126_BlackHand_Mao_JaroAppearance.prefab',
                                                        '',
                                                        6,
                                                        0,
                                                        {}],
                                                       ['9e508da70cead3eefaf216ccf9efec83385d2bbe2847afbb42339f89b3146a08',
                                                        5,
                                                        10,
                                                        {}]],
           'story_1133_BlackHand_Mao_JaroAppearance': [['story_1133_BlackHand_Mao_JaroAppearance',
                                                        '1133_BlackHand_Mao_JaroAppearance',
                                                        'SD_Enemy/1133_BlackHand_Mao_JaroAppearance.prefab',
                                                        '',
                                                        6,
                                                        0,
                                                        {}],
                                                       ['acfb441da7259f54b969692725a24600aa59842c3258c8c3ac0b02c7010b47ff',
                                                        6,
                                                        13,
                                                        {}]],
           'story_1247_Wei_BerserkAppearance': [['story_1247_Wei_BerserkAppearance',
                                                 '1247_Wei_BerserkAppearance',
                                                 'SD_Abnormality/1247_Wei_BerserkAppearance.prefab',
                                                 '',
                                                 16,
                                                 0,
                                                 {}],
                                                ['a5aac75027b04ab9656ba40397f39c47fc10c2dcadd5564d69e0021416fe3a78',
                                                 8,
                                                 24,
                                                 {}]],
           'story_1286_SFamily_Mob_Named_UpgradeAppearance': [['story_1286_SFamily_Mob_Named_UpgradeAppearance',
                                                               '1286_SFamily_Mob_Named_UpgradeAppearance',
                                                               'SD_Enemy/1286_SFamily_Mob_Named_UpgradeAppearance.prefab',
                                                               '',
                                                               21,
                                                               0,
                                                               {}],
                                                              ['5edb7d4784a35b001a127beb3f6353f3c551e12fe26a2102d65e1ad6a9b93f63',
                                                               9,
                                                               22,
                                                               {}]],
           'story_8164_MaouHeathclif_DeadRabbitsAppearance': [['story_8164_MaouHeathclif_DeadRabbitsAppearance',
                                                               '8164_MaouHeathclif_DeadRabbitsAppearance',
                                                               'SD_Enemy/8164_MaouHeathclif_DeadRabbitsAppearance.prefab',
                                                               '',
                                                               8,
                                                               0,
                                                               {}],
                                                              ['e8690c501043bf7206ebcff26375c6b5b85a16bbf73597329d4b08635c1d56ac',
                                                               5,
                                                               16,
                                                               {}]],
           'story_8172_MaouHeathclif_MainAppearance': [['story_8172_MaouHeathclif_MainAppearance',
                                                        '8172_MaouHeathclif_MainAppearance',
                                                        'SD_Enemy/8172_MaouHeathclif_MainAppearance.prefab',
                                                        '',
                                                        11,
                                                        0,
                                                        {}],
                                                       ['d36103217108140fcccadbc3c0eafdb02b9610eb1f72da9f6b94a464578b8aa3',
                                                        6,
                                                        14,
                                                        {}]],
           'story_9999_VergiliusAppearance': [['story_9999_VergiliusAppearance',
                                               '9999_VergiliusAppearance',
                                               'SD_Personality/9999_VergiliusAppearance.prefab',
                                               '',
                                               7,
                                               0,
                                               {}],
                                              ['3269322cdb479be18260cd33ebecd95256eefbd2a4474233a30038c1f8bfc1f7',
                                               5,
                                               17,
                                               {}]],
           'story_9999_Vergilius_EgoAppearance': [['story_9999_Vergilius_EgoAppearance',
                                                   '9999_Vergilius_EgoAppearance',
                                                   'SD_Personality/9999_Vergilius_EgoAppearance.prefab',
                                                   '',
                                                   10,
                                                   0,
                                                   {}],
                                                  ['a22540a77d6cfa9c0e5fd5d6af279dfed3bfd18d7e1814ec74cb949c372efe43',
                                                   5,
                                                   17,
                                                   {}]],
           'story_Fools_10101_YiSang_BaseAppearance': [['story_Fools_10101_YiSang_BaseAppearance',
                                                        'Fools_10101_YiSang_BaseAppearance',
                                                        'SD_Personality/Fools_10101_YiSang_BaseAppearance.prefab',
                                                        '',
                                                        7,
                                                        0,
                                                        {}],
                                                       ['024b1d2cfcf6b43399a929deb7f526bcb2874b2fc92126f6084bd1ef1d51d291',
                                                        3,
                                                        6,
                                                        {}]],
           'story_Fools_10201_Faust_BaseAppearance': [['story_Fools_10201_Faust_BaseAppearance',
                                                       'Fools_10201_Faust_BaseAppearance',
                                                       'SD_Personality/Fools_10201_Faust_BaseAppearance.prefab',
                                                       '',
                                                       4,
                                                       0,
                                                       {}],
                                                      ['e81e2b194c214866bb22877cfc87aca67188aa39bb3f79e4d98791cb129a9ab4',
                                                       3,
                                                       6,
                                                       {}]],
           'story_Fools_10301_Donquixote_BaseAppearance': [['story_Fools_10301_Donquixote_BaseAppearance',
                                                            'Fools_10301_Donquixote_BaseAppearance',
                                                            'SD_Personality/Fools_10301_Donquixote_BaseAppearance.prefab',
                                                            '',
                                                            6,
                                                            0,
                                                            {}],
                                                           ['7c7d3a2003eb201b70c0d53a9f863f470b66e32010c85dba063183a74d22c0b1',
                                                            3,
                                                            5,
                                                            {}]],
           'story_Fools_10401_Ryoshu_BaseAppearance': [['story_Fools_10401_Ryoshu_BaseAppearance',
                                                        'Fools_10401_Ryoshu_BaseAppearance',
                                                        'SD_Personality/Fools_10401_Ryoshu_BaseAppearance.prefab',
                                                        '',
                                                        8,
                                                        0,
                                                        {}],
                                                       ['aa1ebd20f9825141548003216fbe0bb42e22a6a913ce7c89805edd09be7b88ae',
                                                        3,
                                                        6,
                                                        {}]],
           'story_Fools_10501_Meursault_BaseAppearance': [['story_Fools_10501_Meursault_BaseAppearance',
                                                           'Fools_10501_Meursault_BaseAppearance',
                                                           'SD_Personality/Fools_10501_Meursault_BaseAppearance.prefab',
                                                           '',
                                                           8,
                                                           0,
                                                           {}],
                                                          ['d538f7296494dbb784c8a45d821108578f6a0e5449aef99395fe3ce0da49ec7e',
                                                           3,
                                                           7,
                                                           {}]],
           'story_Fools_10601_Honglu_BaseAppearance': [['story_Fools_10601_Honglu_BaseAppearance',
                                                        'Fools_10601_Honglu_BaseAppearance',
                                                        'SD_Personality/Fools_10601_Honglu_BaseAppearance.prefab',
                                                        '',
                                                        6,
                                                        0,
                                                        {}],
                                                       ['1730311c4644b447a702fec584df92089306888f27734a57e8d33358ca778a28',
                                                        3,
                                                        5,
                                                        {}]],
           'story_Fools_10701_Heathclif_BaseAppearance': [['story_Fools_10701_Heathclif_BaseAppearance',
                                                           'Fools_10701_Heathclif_BaseAppearance',
                                                           'SD_Personality/Fools_10701_Heathclif_BaseAppearance.prefab',
                                                           '',
                                                           7,
                                                           0,
                                                           {}],
                                                          ['aaef5a742576d62378b1e6cb4785b02ddac84afbf48c30c59e208e98ab8c8751',
                                                           3,
                                                           5,
                                                           {}]],
           'story_Fools_10801_Ishmael_BaseAppearance': [['story_Fools_10801_Ishmael_BaseAppearance',
                                                         'Fools_10801_Ishmael_BaseAppearance',
                                                         'SD_Personality/Fools_10801_Ishmael_BaseAppearance.prefab',
                                                         '',
                                                         4,
                                                         0,
                                                         {}],
                                                        ['fecd20c230dd1d946379fca452af6e508c6b3abe9cd3ab089089939b0957acdc',
                                                         3,
                                                         3,
                                                         {}]],
           'story_Fools_10901_Rodion_BaseAppearance': [['story_Fools_10901_Rodion_BaseAppearance',
                                                        'Fools_10901_Rodion_BaseAppearance',
                                                        'SD_Personality/Fools_10901_Rodion_BaseAppearance.prefab',
                                                        '',
                                                        8,
                                                        0,
                                                        {}],
                                                       ['8d092788bfb7448e9717cb81d1422574685ac6ca8b92dd3c20e2efe58745265f',
                                                        1,
                                                        4,
                                                        {}]],
           'story_Fools_11001_Sinclair_BaseAppearance': [['story_Fools_11001_Sinclair_BaseAppearance',
                                                          'Fools_11001_Sinclair_BaseAppearance',
                                                          'SD_Personality/Fools_11001_Sinclair_BaseAppearance.prefab',
                                                          '',
                                                          6,
                                                          0,
                                                          {}],
                                                         ['dd8185f991aa6b1faefb8a066188b01564d23c3e8d0ba640ed42df3210acfac2',
                                                          3,
                                                          7,
                                                          {}]],
           'story_Fools_11101_Outis_BaseAppearance': [['story_Fools_11101_Outis_BaseAppearance',
                                                       'Fools_11101_Outis_BaseAppearance',
                                                       'SD_Personality/Fools_11101_Outis_BaseAppearance.prefab',
                                                       '',
                                                       8,
                                                       0,
                                                       {}],
                                                      ['06f46ee9ed52cf7383de5393c887006fdc93d275fef97def37111972ed5e17bc',
                                                       3,
                                                       6,
                                                       {}]],
           'story_Fools_11201_Gregor_BaseAppearance': [['story_Fools_11201_Gregor_BaseAppearance',
                                                        'Fools_11201_Gregor_BaseAppearance',
                                                        'SD_Personality/Fools_11201_Gregor_BaseAppearance.prefab',
                                                        '',
                                                        6,
                                                        0,
                                                        {}],
                                                       ['479ce7f41411ef197e1e6f99cc0c0a235727274e0d11343b01a15131a0625b7e',
                                                        3,
                                                        4,
                                                        {}]],
           'story_Fools_9999_VergiliusAppearance': [['story_Fools_9999_VergiliusAppearance',
                                                     'Fools_9999_VergiliusAppearance',
                                                     'SD_Enemy/Fools_9999_VergiliusAppearance.prefab',
                                                     '',
                                                     5,
                                                     0,
                                                     {'BattleSpeechBubbleDlg.json': {'special_vergil_s3': 1}}],
                                                    ['f3ee1a1de4728254a9758f07ea4dbbc7d72b98a509408487668739c6820e6ff7',
                                                     4,
                                                     7,
                                                     {'special_vergil_s3': [10]}]]},
 'mapping': {'story_10215_Faust_Ring_Disciple_CastOffAppearance': [[7, 2], [8, 4], [9, 2], [10, 1], [17, 2], [37, 1]],
             'story_10314_Donquixote_Index_Disciple_AwakenAppearance': [[7, 2],
                                                                        [8, 2],
                                                                        [9, 5],
                                                                        [10, 2],
                                                                        [17, 3],
                                                                        [37, 1]],
             'story_10401_Ryoshu_Base_CP9Appearance': [[8, 2], [9, 2]],
             'story_10701_Heathclif_Base_C6Appearance': [[8, 2], [9, 3]],
             'story_10710_Heathclif_WHunt_RideAppearance': [[7, 2], [8, 2], [9, 2], [10, 2], [17, 3], [37, 2]],
             'story_1079': [[7, 2],
                            [8, 1],
                            [9, 1],
                            [10, 3],
                            [11, 1],
                            [12, 1],
                            [13, 1],
                            [14, 2],
                            [15, 3],
                            [16, 3],
                            [24, 2],
                            [37, 5]],
             'story_10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance': [[7, 2],
                                                                             [8, 2],
                                                                             [9, 4],
                                                                             [11, 2],
                                                                             [12, 4],
                                                                             [17, 3],
                                                                             [37, 1]],
             'story_11009_Sinclair_Philip_AwakenAppearance': [[7, 1], [8, 4], [9, 1], [17, 2]],
             'story_11016_Sinclair_Buffet_PerfectAppearance': [[7, 3],
                                                               [8, 3],
                                                               [9, 4],
                                                               [10, 3],
                                                               [11, 2],
                                                               [12, 2],
                                                               [13, 3],
                                                               [14, 2],
                                                               [16, 1],
                                                               [17, 4],
                                                               [37, 2]],
             'story_1126_BlackHand_Mao_JaroAppearance': [[7, 1], [8, 1], [9, 1], [10, 2], [11, 2], [17, 1]],
             'story_1133_BlackHand_Mao_JaroAppearance': [[7, 1], [8, 1], [9, 1], [10, 2], [11, 2], [12, 3], [17, 1]],
             'story_1135_NLONL_ContemptSpiral_JiahuanAppearance': [[7, 2],
                                                                   [8, 2],
                                                                   [9, 3],
                                                                   [10, 1],
                                                                   [11, 2],
                                                                   [12, 2],
                                                                   [13, 1],
                                                                   [17, 2]],
             'story_1136_NLONL_DerSchutze_GuboAppearance': [[7, 1],
                                                            [8, 1],
                                                            [9, 2],
                                                            [10, 3],
                                                            [11, 2],
                                                            [12, 2],
                                                            [13, 2],
                                                            [14, 3],
                                                            [17, 2]],
             'story_1137_JiaqiuAppearance': [[7, 2],
                                             [8, 2],
                                             [9, 3],
                                             [10, 1],
                                             [11, 1],
                                             [12, 1],
                                             [13, 5],
                                             [14, 1],
                                             [15, 1],
                                             [16, 1],
                                             [17, 2],
                                             [37, 2]],
             'story_1145_Thumb_LeiHengAppearance': [[7, 2], [8, 3], [9, 2], [11, 2], [13, 2], [17, 3]],
             'story_1146_Elder_1Appearance': [[7, 2], [8, 1], [9, 1], [10, 2], [11, 2], [12, 1], [17, 3]],
             'story_1152_Elder_2Appearance': [[7, 2],
                                              [8, 1],
                                              [9, 2],
                                              [10, 1],
                                              [11, 2],
                                              [13, 2],
                                              [14, 2],
                                              [15, 1],
                                              [16, 1],
                                              [17, 2],
                                              [24, 1],
                                              [25, 1],
                                              [26, 1]],
             'story_1247_Wei_BerserkAppearance': [[7, 2],
                                                  [8, 4],
                                                  [9, 1],
                                                  [10, 2],
                                                  [11, 1],
                                                  [12, 1],
                                                  [13, 3],
                                                  [14, 1],
                                                  [17, 3],
                                                  [37, 3]],
             'story_1286_SFamily_Mob_Named_UpgradeAppearance': [[7, 2],
                                                                [8, 2],
                                                                [9, 4],
                                                                [10, 2],
                                                                [11, 1],
                                                                [13, 4],
                                                                [14, 4],
                                                                [17, 3]],
             'story_1306_Thumb_DiscipleAppearance': [[7, 2], [8, 2], [9, 4], [10, 2], [11, 2], [17, 3], [37, 2]],
             'story_1314_Thumb_FatherAppearance': [[7, 1],
                                                   [8, 2],
                                                   [9, 2],
                                                   [10, 3],
                                                   [11, 3],
                                                   [12, 4],
                                                   [13, 1],
                                                   [17, 5],
                                                   [37, 1]],
             'story_1318_Pinky_DiscipleAppearance': [[8, 1],
                                                     [9, 2],
                                                     [10, 2],
                                                     [11, 1],
                                                     [13, 1],
                                                     [15, 2],
                                                     [16, 3],
                                                     [17, 3],
                                                     [37, 1]],
             'story_1319_RingFinger_DiscipleAppearance': [[7, 4], [8, 2], [9, 4], [10, 2], [11, 3], [17, 2], [37, 2]],
             'story_1322_Pinky_Father2pAppearance': [[7, 1],
                                                     [8, 2],
                                                     [9, 1],
                                                     [10, 1],
                                                     [11, 1],
                                                     [12, 1],
                                                     [13, 1],
                                                     [37, 1]],
             'story_1322_Pinky_FatherAppearance': [[7, 1],
                                                   [8, 2],
                                                   [9, 1],
                                                   [10, 1],
                                                   [11, 1],
                                                   [12, 1],
                                                   [13, 1],
                                                   [15, 1],
                                                   [16, 4]],
             'story_1325_Index_Disciple_NormalAppearance': [[7, 2], [8, 3], [9, 3], [10, 5], [17, 2]],
             'story_1325_Index_discipleAppearance': [[7, 2], [8, 1], [9, 3], [10, 2], [11, 2], [12, 2]],
             'story_1327_MiddleFinger_fatherAppearance': [[7, 2], [8, 2], [9, 3], [10, 3], [11, 2], [12, 7], [17, 3]],
             'story_1327_MiddleFinger_father_Phase4Appearance': [[7, 2],
                                                                 [8, 3],
                                                                 [9, 7],
                                                                 [10, 1],
                                                                 [11, 3],
                                                                 [12, 4],
                                                                 [17, 4],
                                                                 [37, 1]],
             'story_1328_MiddleFinger_discipleAppearance': [[7, 2], [8, 2], [9, 1], [10, 3], [11, 2], [12, 1]],
             'story_1331_RingFinger_FatherAppearance': [[7, 1], [8, 2], [9, 4], [10, 1], [13, 2], [14, 1], [15, 1]],
             'story_1336_RingFinger_Disciple_CastoffAppearance': [[7, 2],
                                                                  [8, 3],
                                                                  [9, 3],
                                                                  [10, 3],
                                                                  [11, 1],
                                                                  [12, 2],
                                                                  [17, 2],
                                                                  [37, 2]],
             'story_1339': [[7, 1], [8, 1], [9, 1], [10, 1], [11, 1], [12, 1], [13, 1], [14, 1], [15, 1]],
             'story_1343': [[7, 1], [8, 1], [9, 1], [10, 2], [11, 3], [12, 1], [17, 2]],
             'story_1347_Index_fatherAppearance': [[7, 3],
                                                   [8, 3],
                                                   [9, 4],
                                                   [10, 3],
                                                   [11, 3],
                                                   [12, 3],
                                                   [13, 3],
                                                   [14, 3],
                                                   [15, 4],
                                                   [16, 4],
                                                   [20, 3],
                                                   [21, 5],
                                                   [32, 2],
                                                   [33, 3]],
             'story_1348_Index_father_Phase2Appearance': [[7, 3],
                                                          [8, 3],
                                                          [9, 4],
                                                          [10, 3],
                                                          [11, 3],
                                                          [12, 3],
                                                          [13, 3],
                                                          [14, 3],
                                                          [15, 4],
                                                          [16, 4],
                                                          [20, 3],
                                                          [21, 5],
                                                          [32, 2],
                                                          [33, 3]],
             'story_1353_Pinky_DiscipleAppearance': [[8, 1],
                                                     [9, 2],
                                                     [10, 2],
                                                     [11, 1],
                                                     [13, 1],
                                                     [15, 2],
                                                     [16, 3],
                                                     [17, 3],
                                                     [37, 1]],
             'story_1354_RingFinger_DiscipleAppearance': [[7, 4], [8, 2], [9, 4], [10, 2], [11, 3], [17, 2], [37, 2]],
             'story_1355_Index_DiscipleAppearance': [[7, 2], [8, 1], [9, 3], [10, 2], [11, 2], [12, 2]],
             'story_1355_Index_Disciple_NormalAppearance': [[7, 1], [8, 3], [9, 3], [10, 5], [17, 2]],
             'story_1450_Distorted_ChoiAppearance': [[24, 1]],
             'story_1450_Distorted_ChoiAppearance2p': [[10, 1], [14, 1], [24, 1]],
             'story_1465_LaNoirContemporaryAppearance': [[12, 1]],
             'story_1466_LaRougeHighdomesticAppearance': [[11, 2]],
             'story_1474_B1SabsalPuppetAppearance': [[7, 2],
                                                     [8, 2],
                                                     [9, 2],
                                                     [10, 1],
                                                     [11, 1],
                                                     [12, 1],
                                                     [13, 1],
                                                     [14, 1],
                                                     [15, 1]],
             'story_1483_4F_LeNoir_Shoes_BAppearance': [[9, 1]],
             'story_1484_Buffet_ImmatureAppearance': [[7, 1],
                                                      [8, 2],
                                                      [9, 1],
                                                      [10, 2],
                                                      [11, 1],
                                                      [12, 1],
                                                      [13, 1],
                                                      [14, 1],
                                                      [15, 1],
                                                      [16, 1],
                                                      [17, 3],
                                                      [24, 1],
                                                      [25, 3],
                                                      [26, 1],
                                                      [37, 3]],
             'story_1485_WarderAppearance': [[9, 1], [10, 1], [11, 1]],
             'story_1486_Warder_2pAppearance': [[12, 1], [13, 3]],
             'story_1487_Warder_3pAppearance': [[12, 1], [13, 1], [14, 1]],
             'story_1495_3F_ScissorsAppearance': [[7, 2], [8, 3], [9, 4], [10, 4], [11, 2], [12, 5], [17, 3]],
             'story_1496_B2_Needle_KingAppearance': [[13, 1], [15, 1], [16, 1]],
             'story_1503_BlackThreadAppearance': [[7, 2],
                                                  [8, 1],
                                                  [9, 1],
                                                  [10, 3],
                                                  [11, 1],
                                                  [12, 1],
                                                  [13, 1],
                                                  [14, 2],
                                                  [17, 3],
                                                  [37, 1]],
             'story_1517_Buffet_PerfectAppearance': [[7, 2],
                                                     [8, 2],
                                                     [9, 2],
                                                     [10, 1],
                                                     [11, 1],
                                                     [13, 3],
                                                     [14, 2],
                                                     [27, 1]],
             'story_1522_JeanneAppearance': [[7, 2], [8, 2], [9, 2], [17, 3]],
             'story_1523_Jeanne2pAppearance': [[10, 2], [11, 3], [17, 2]],
             'story_1524_Jeanne3pAppearance': [[8, 3]],
             'story_1580_SalvadorAppearance': [[7, 3], [8, 5], [9, 4], [10, 3], [11, 2], [12, 2], [17, 3], [37, 2]],
             'story_1581_YunaAppearance': [[7, 2],
                                           [8, 2],
                                           [9, 3],
                                           [10, 2],
                                           [11, 1],
                                           [12, 1],
                                           [13, 2],
                                           [17, 3],
                                           [37, 2]],
             'story_1582_PhilipAppearance': [[7, 2], [8, 3], [9, 2], [10, 1], [17, 3]],
             'story_1583_OscarAppearance': [[7, 2], [8, 2], [9, 2], [10, 2], [11, 4], [17, 3], [37, 2]],
             'story_1584_PamelyAppearance': [[7, 2], [8, 3], [9, 4], [10, 3], [11, 14], [17, 3], [37, 1]],
             'story_1585_PamelaAppearance': [[7, 2], [8, 2], [9, 3], [10, 3], [11, 12], [12, 7], [17, 3], [37, 2]],
             'story_1587_Philip_AwakenAppearance': [[7, 2], [8, 3], [9, 1], [10, 2], [17, 3]],
             'story_30501_Meursault_KimSatGatAwakenAppearance': [[7, 2], [8, 3], [9, 1], [10, 5], [17, 2]],
             'story_400002_LindaiyuAppearance': [[7, 1], [8, 1], [9, 4], [17, 1]],
             'story_400003_QueenOfHatred': [[7, 2],
                                            [8, 1],
                                            [9, 4],
                                            [10, 1],
                                            [11, 1],
                                            [12, 1],
                                            [13, 1],
                                            [17, 3],
                                            [37, 2]],
             'story_400005_Jiashichun_CultivationAppearance': [[9, 1], [11, 1], [16, 3]],
             'story_400006_VespaAppearance': [[7, 2], [8, 2], [9, 1], [11, 1], [12, 3], [14, 4], [15, 5], [16, 5]],
             'story_400007_LCE_AlyssaAppearance': [[7, 1], [8, 3], [9, 1], [10, 2], [17, 1], [37, 1]],
             'story_400008_LCE_HoheheimAppearance': [[7, 2], [8, 3], [9, 4], [17, 1]],
             'story_400010_MosesAppearance': [[7, 2], [8, 1], [9, 1], [10, 2], [11, 2], [15, 2], [16, 1], [17, 2]],
             'story_400011_EzraAppearance': [[7, 2], [8, 3], [9, 3], [10, 1], [11, 4], [17, 5], [37, 5]],
             'story_400012_VergiliusAppearance': [[7, 1], [8, 1], [9, 2], [10, 2], [11, 3], [17, 2]],
             'story_400012_Vergilius_EgoAppearance': [[7, 2], [8, 1], [9, 2], [10, 3], [11, 5], [17, 3]],
             'story_400013_Sinclair_FutureAppearance': [[7, 2],
                                                        [8, 3],
                                                        [9, 2],
                                                        [10, 2],
                                                        [11, 1],
                                                        [12, 2],
                                                        [17, 4],
                                                        [37, 1]],
             'story_400025_YiSang_KidAppearance': [[7, 1], [8, 2], [9, 2], [17, 1]],
             'story_400026_Faust_KidAppearance': [[7, 1], [8, 2], [9, 3], [17, 1]],
             'story_400027_Donquixote_KidAppearance': [[7, 1], [8, 1], [9, 2], [17, 1]],
             'story_400028_Ryoshu_KidAppearance': [[7, 1], [8, 2], [9, 2], [17, 2]],
             'story_400029_Meursault_KidAppearance': [[7, 2], [8, 2], [9, 3], [17, 2]],
             'story_400030_Honglu_KidAppearance': [[7, 1], [8, 2], [9, 2], [17, 2]],
             'story_400031_Heathcliff_KidAppearance': [[7, 1], [8, 2], [9, 3], [17, 1]],
             'story_400032_Ishmael_KidAppearance': [[7, 1], [8, 1], [9, 3], [17, 2]],
             'story_400033_Rodion_KidAppearance': [[7, 1], [8, 1], [9, 2], [17, 1]],
             'story_400034_Sinclair_KidAppearance': [[7, 1], [8, 2], [9, 3], [17, 2]],
             'story_400035_Outis_KidAppearance': [[7, 2], [8, 4], [9, 2], [17, 2]],
             'story_400036_Gregor_KidAppearance': [[7, 1], [8, 1], [9, 1], [17, 2]],
             'story_400037_MiddleFinger_discipleAllyAppearance': [[7, 2],
                                                                  [8, 3],
                                                                  [9, 2],
                                                                  [10, 4],
                                                                  [11, 8],
                                                                  [12, 2],
                                                                  [17, 3]],
             'story_400041_LittleBuffeAppearance': [[8, 2]],
             'story_400041_LittleBuffe_2pAppearance': [[7, 4], [8, 2], [12, 6], [25, 1], [29, 6]],
             'story_400041_LittleBuffe_3pAppearance': [[7, 4], [8, 1], [12, 6]],
             'story_40501_Meursault_KimSatGatBeforeAppearance': [[7, 2], [8, 2], [9, 1], [10, 7], [17, 2]],
             'story_8099_MiddleFinger_RicardoAppearance': [[7, 2],
                                                           [8, 2],
                                                           [9, 2],
                                                           [12, 2],
                                                           [13, 1],
                                                           [14, 3],
                                                           [15, 3],
                                                           [17, 1]],
             'story_8099_MiddleFinger_Ricardo_2Appearance': [[7, 2],
                                                             [8, 2],
                                                             [9, 2],
                                                             [10, 2],
                                                             [11, 3],
                                                             [12, 2],
                                                             [13, 1],
                                                             [14, 3],
                                                             [15, 3],
                                                             [16, 3]],
             'story_8105_AhabAppearance': [[7, 2], [8, 2], [9, 2], [10, 3], [11, 2], [17, 2]],
             'story_8106_Ahab_AwakenAppearance': [[7, 2],
                                                  [8, 2],
                                                  [9, 1],
                                                  [10, 1],
                                                  [11, 2],
                                                  [12, 1],
                                                  [13, 1],
                                                  [14, 2],
                                                  [15, 1],
                                                  [17, 3]],
             'story_8113_SantaOgreAppearance': [[7, 2], [8, 3], [9, 1], [17, 2]],
             'story_8153_KimSatGat_ErodeAppearance': [[7, 2], [8, 2], [9, 1], [10, 2], [11, 2]],
             'story_8164_MaouHeathclif_DeadRabbitsAppearance': [[8, 1], [9, 3], [10, 2], [11, 2], [17, 1]],
             'story_8172_MaouHeathclif_MainAppearance': [[7, 1], [8, 2], [9, 3], [10, 1], [11, 3], [12, 1], [17, 1]],
             'story_8173_MaouHeathclif_Main2Appearance': [[7, 1],
                                                          [8, 3],
                                                          [9, 1],
                                                          [10, 1],
                                                          [11, 3],
                                                          [12, 2],
                                                          [13, 3],
                                                          [14, 1],
                                                          [15, 2],
                                                          [17, 1]],
             'story_8173_MaouHeathclif_RideAppearance': [[7, 1],
                                                         [8, 3],
                                                         [9, 1],
                                                         [10, 1],
                                                         [11, 3],
                                                         [12, 2],
                                                         [13, 3],
                                                         [14, 1],
                                                         [15, 2],
                                                         [17, 1]],
             'story_8174_CathyAppearance': [[7, 1], [8, 1], [9, 1]],
             'story_8277_TimeGolemAppearance': [[7, 2], [8, 2], [9, 3], [10, 2], [12, 1], [17, 2]],
             'story_8278_TimeGolemAppearance': [[7, 1], [8, 3], [9, 2], [10, 2], [11, 3], [12, 1], [17, 2]],
             'story_8350_CassetteAppearance': [[7, 1],
                                               [8, 1],
                                               [9, 2],
                                               [10, 3],
                                               [11, 1],
                                               [12, 1],
                                               [13, 1],
                                               [14, 4],
                                               [17, 3]],
             'story_8372_Barber_NicoleAppearance': [[7, 1], [8, 2], [9, 3], [10, 3], [12, 2], [13, 1], [17, 1]],
             'story_8380_SanchoAppearance': [[7, 2],
                                             [8, 2],
                                             [9, 1],
                                             [10, 1],
                                             [11, 2],
                                             [12, 2],
                                             [13, 1],
                                             [14, 2],
                                             [15, 2],
                                             [16, 1],
                                             [24, 1]],
             'story_8381_Dulcinea_BossAppearance': [[7, 1],
                                                    [8, 1],
                                                    [9, 2],
                                                    [10, 2],
                                                    [11, 1],
                                                    [12, 1],
                                                    [14, 2],
                                                    [15, 1]],
             'story_8410_RealDon_2pAppearance': [[7, 2],
                                                 [8, 2],
                                                 [9, 3],
                                                 [10, 2],
                                                 [11, 5],
                                                 [12, 2],
                                                 [13, 3],
                                                 [14, 1],
                                                 [15, 2],
                                                 [16, 6],
                                                 [24, 4],
                                                 [25, 4]],
             'story_8582_Ahab_Awaken_MirrorAppearance': [[1, 1],
                                                         [7, 2],
                                                         [8, 2],
                                                         [9, 1],
                                                         [10, 1],
                                                         [11, 2],
                                                         [12, 1],
                                                         [13, 1],
                                                         [14, 2],
                                                         [15, 1],
                                                         [17, 3]],
             'story_8999_VergiliusKkomiAppearance': [[7, 1], [8, 2], [9, 1], [10, 1], [12, 1]],
             'story_90187_Sweepers_AAppearance': [[8, 1], [9, 1]],
             'story_90188_Sweepers_BAppearance': [[7, 1], [8, 1], [9, 1]],
             'story_90189_Sweepers_CAppearance': [[7, 1], [8, 1], [9, 1]],
             'story_90190_Sweepers_DAppearance': [[7, 1], [8, 1]],
             'story_91018_CyborgFixer_Blood_SwordAppearance': [[7, 1], [8, 3], [9, 2], [10, 2], [11, 3], [17, 1]],
             'story_91020_MiddleFinger_MiddleBroAppearance': [[7, 1], [8, 2], [9, 3], [10, 3], [11, 2], [17, 3]],
             'story_91026_Sinclair_Base_TrainingAppearance': [[7, 1], [8, 3], [9, 2], [10, 5]],
             'story_91063_Pin_AAppearance': [[9, 1]],
             'story_91064_Pin_BAppearance': [[9, 3]],
             'story_9999_VergiliusAppearance': [[7, 1], [8, 1], [9, 2], [10, 2], [11, 3], [17, 2]],
             'story_9999_Vergilius_EgoAppearance': [[7, 2], [8, 1], [9, 2], [10, 3], [11, 5], [17, 3]],
             'story_Fools_10101_YiSang_BaseAppearance': [[7, 1], [8, 2], [9, 4]],
             'story_Fools_10201_Faust_BaseAppearance': [[7, 1], [8, 1], [9, 2]],
             'story_Fools_10301_Donquixote_BaseAppearance': [[7, 1], [8, 1], [9, 4]],
             'story_Fools_10401_Ryoshu_BaseAppearance': [[7, 1], [8, 3], [9, 4]],
             'story_Fools_10501_Meursault_BaseAppearance': [[7, 2], [8, 2], [9, 4]],
             'story_Fools_10601_Honglu_BaseAppearance': [[7, 1], [8, 2], [9, 3]],
             'story_Fools_10701_Heathclif_BaseAppearance': [[7, 1], [8, 2], [9, 4]],
             'story_Fools_10801_Ishmael_BaseAppearance': [[7, 1], [8, 1], [9, 3]],
             'story_Fools_10901_Rodion_BaseAppearance': [[7, 1], [8, 2], [9, 5]],
             'story_Fools_11001_Sinclair_BaseAppearance': [[7, 1], [8, 3], [9, 2]],
             'story_Fools_11101_Outis_BaseAppearance': [[7, 3], [8, 2], [9, 3]],
             'story_Fools_11201_Gregor_BaseAppearance': [[7, 1], [8, 2], [9, 3]],
             'story_Fools_9999_VergiliusAppearance': [[7, 1], [8, 2], [9, 1], [10, 1]]}}
for _look,(_stage,_binary) in _VOICE_TRACKS['extra'].items():
    _STORY_INDEX['looks'][_look]=[_stage]
    _STORY_INDEX['contracts'][_look]=_binary


# A shared line is one locale record with one backup identity, even when many
# physical models reference it. The action list comes from each model separately.
_SHARED_LINES = {'10SV-078_a': {'backup': ['story_1523_Jeanne2pAppearance', '1523'],
                'declared': ['1522', '1523'],
                'file': 'BattleSpeechBubbleDlg-a1c10p3.json',
                'owners': ['1522', '1523'],
                'tracks': {'story_1523_Jeanne2pAppearance': [11]}},
 '10SV-078_b': {'backup': ['story_1523_Jeanne2pAppearance', '1523'],
                'declared': ['1522', '1523'],
                'file': 'BattleSpeechBubbleDlg-a1c10p3.json',
                'owners': ['1522', '1523'],
                'tracks': {'story_1523_Jeanne2pAppearance': [11]}},
 '10SV-078_c': {'backup': ['story_1523_Jeanne2pAppearance', '1523'],
                'declared': ['1522', '1523'],
                'file': 'BattleSpeechBubbleDlg-a1c10p3.json',
                'owners': ['1522', '1523'],
                'tracks': {'story_1523_Jeanne2pAppearance': [11]}},
 '10SV-100': {'backup': ['story_91064_Pin_BAppearance', '91064'],
              'declared': ['10717', '91064'],
              'file': 'BattleSpeechBubbleDlg-a1c10p1.json',
              'owners': ['10717', '91064'],
              'tracks': {'story_91064_Pin_BAppearance': [9]}},
 '10SV-100-01': {'backup': ['story_91063_Pin_AAppearance', '91063'],
                 'declared': ['91063', '91064'],
                 'file': 'BattleSpeechBubbleDlg-a1c10p1.json',
                 'owners': ['91063', '91064'],
                 'tracks': {'story_91063_Pin_AAppearance': [9], 'story_91064_Pin_BAppearance': [9]}},
 '6SV-002_2': {'backup': ['story_8277_TimeGolemAppearance', '8277'],
               'declared': ['8277', '8278'],
               'file': 'BattleSpeechBubbleDlg.json',
               'owners': ['8277', '8278'],
               'tracks': {'story_8277_TimeGolemAppearance': [8], 'story_8278_TimeGolemAppearance': [8]}},
 '6SV-002_3': {'backup': ['story_8277_TimeGolemAppearance', '8277'],
               'declared': ['8277', '8278'],
               'file': 'BattleSpeechBubbleDlg.json',
               'owners': ['8277', '8278'],
               'tracks': {'story_8277_TimeGolemAppearance': [9], 'story_8278_TimeGolemAppearance': [9]}},
 '85SV-056': {'backup': ['story_1584_PamelyAppearance', '1584'],
              'declared': ['1584', '1585'],
              'file': 'BattleSpeechBubbleDlg-walpu10.json',
              'owners': ['1584', '1585'],
              'tracks': {'story_1584_PamelyAppearance': [11], 'story_1585_PamelaAppearance': [11]}},
 '85SV-065_2': {'backup': ['story_1584_PamelyAppearance', '1584'],
                'declared': ['1584', '1585'],
                'file': 'BattleSpeechBubbleDlg-walpu10.json',
                'owners': ['1584', '1585'],
                'tracks': {'story_1584_PamelyAppearance': [11], 'story_1585_PamelaAppearance': [11]}},
 '9SV-BAT16-05-1': {'backup': ['story_1319_RingFinger_DiscipleAppearance', '1319'],
                    'declared': [],
                    'file': 'BattleSpeechBubbleDlg-a1c9p1.json',
                    'owners': ['1319', '1354'],
                    'tracks': {'story_1319_RingFinger_DiscipleAppearance': [7],
                               'story_1354_RingFinger_DiscipleAppearance': [7]}},
 '9SV-BAT16-05-2': {'backup': ['story_1319_RingFinger_DiscipleAppearance', '1319'],
                    'declared': ['1319', '1354'],
                    'file': 'BattleSpeechBubbleDlg-a1c9p1.json',
                    'owners': ['1319', '1354'],
                    'tracks': {'story_1319_RingFinger_DiscipleAppearance': [7, 10],
                               'story_1354_RingFinger_DiscipleAppearance': [7, 10]}},
 '9SV-BAT16-06-1': {'backup': ['story_1319_RingFinger_DiscipleAppearance', '1319'],
                    'declared': ['1319', '1354'],
                    'file': 'BattleSpeechBubbleDlg-a1c9p1.json',
                    'owners': ['1319', '1354'],
                    'tracks': {'story_1319_RingFinger_DiscipleAppearance': [11],
                               'story_1354_RingFinger_DiscipleAppearance': [11]}},
 '9SV-BAT16-06-2': {'backup': ['story_1319_RingFinger_DiscipleAppearance', '1319'],
                    'declared': ['1319', '1354'],
                    'file': 'BattleSpeechBubbleDlg-a1c9p1.json',
                    'owners': ['1319', '1354'],
                    'tracks': {'story_1319_RingFinger_DiscipleAppearance': [11],
                               'story_1354_RingFinger_DiscipleAppearance': [11]}},
 '9SV-BAT18-BR3-3': {'backup': ['story_1325_Index_Disciple_NormalAppearance', '1325'],
                     'declared': ['1325', '1355'],
                     'file': 'BattleSpeechBubbleDlg.json',
                     'owners': ['1325', '1355'],
                     'tracks': {'story_1325_Index_discipleAppearance': [8],
                                'story_1355_Index_DiscipleAppearance': [8]}},
 '9SV-BAT18-BR3-3-01': {'backup': ['story_1325_Index_Disciple_NormalAppearance', '1325'],
                        'declared': ['1325', '1355'],
                        'file': 'BattleSpeechBubbleDlg.json',
                        'owners': ['1325', '1355'],
                        'tracks': {'story_1325_Index_Disciple_NormalAppearance': [9, 10],
                                   'story_1355_Index_Disciple_NormalAppearance': [9, 10]}},
 'battle_c_8106_1': {'backup': ['story_8106_Ahab_AwakenAppearance', '8106'],
                     'declared': ['8106', '8582'],
                     'file': 'BattleSpeechBubbleDlg.json',
                     'owners': ['8106', '8582'],
                     'tracks': {'story_8106_Ahab_AwakenAppearance': [10],
                                'story_8582_Ahab_Awaken_MirrorAppearance': [10]}},
 'battle_c_8106_2': {'backup': ['story_8106_Ahab_AwakenAppearance', '8106'],
                     'declared': ['8106', '8582'],
                     'file': 'BattleSpeechBubbleDlg.json',
                     'owners': ['8106', '8582'],
                     'tracks': {'story_8106_Ahab_AwakenAppearance': [13],
                                'story_8582_Ahab_Awaken_MirrorAppearance': [13]}},
 'battle_c_8106_3': {'backup': ['story_8106_Ahab_AwakenAppearance', '8106'],
                     'declared': ['8106', '8582'],
                     'file': 'BattleSpeechBubbleDlg.json',
                     'owners': ['8106', '8582'],
                     'tracks': {'story_8106_Ahab_AwakenAppearance': [15],
                                'story_8582_Ahab_Awaken_MirrorAppearance': [15]}},
 'battle_s3_10211_1_4-02': {'backup': ['10211', '10211'],
                            'declared': ['10211', '400007'],
                            'file': 'BattleSpeechBubbleDlg.json',
                            'owners': ['10211', '400007'],
                            'tracks': {'story_400007_LCE_AlyssaAppearance': [10]}},
 'battle_s3_10508_1_1-01': {'backup': ['10508', '10508'],
                            'declared': ['10508', '40501'],
                            'file': 'BattleSpeechBubbleDlg.json',
                            'owners': ['10508', '40501'],
                            'tracks': {'story_40501_Meursault_KimSatGatBeforeAppearance': [9]}},
 'battle_s3_10508_1_1-02': {'backup': ['10508', '10508'],
                            'declared': ['10508', '40501'],
                            'file': 'BattleSpeechBubbleDlg.json',
                            'owners': ['10508', '40501'],
                            'tracks': {'story_40501_Meursault_KimSatGatBeforeAppearance': [10]}},
 'battle_s3_10508_1_4': {'backup': ['10508', '10508'],
                         'declared': ['10508', '40501'],
                         'file': 'BattleSpeechBubbleDlg.json',
                         'owners': ['10508', '40501'],
                         'tracks': {'story_40501_Meursault_KimSatGatBeforeAppearance': [10]}},
 'battle_s3_10508_1_4-03': {'backup': ['10508', '10508'],
                            'declared': ['10508', '40501'],
                            'file': 'BattleSpeechBubbleDlg.json',
                            'owners': ['10508', '40501'],
                            'tracks': {'story_40501_Meursault_KimSatGatBeforeAppearance': [10]}},
 'battle_selection2_8105_1-01': {'backup': ['story_8582_Ahab_Awaken_MirrorAppearance', '8582'],
                                 'declared': ['8105', '8582'],
                                 'file': 'BattleSpeechBubbleDlg.json',
                                 'owners': ['8105', '8582'],
                                 'tracks': {'story_8582_Ahab_Awaken_MirrorAppearance': [1]}}}
for _k,_info in _SHARED_LINES.items():
    _STORY_EVENTS[('LLC_zh-CN/'+_info['file'],_k)]=tuple(_info['backup'])
for _forms in _STORY_INDEX['looks'].values():
    for _s in _forms:
        for _k,_info in _SHARED_LINES.items():
            if _s[0] in _info['tracks']:
                _s[6].setdefault(_info['file'],{})[_k]=1
                _STORY_INDEX['contracts'][_s[0]][3][_k]=_info['tracks'][_s[0]]


# Keys for a single physical model. An unassigned speaker stays unassigned.
_MOTION_BUBBLES = {'85SV-078': ['story_1247_Wei_BerserkAppearance', 10, 'BattleSpeechBubbleDlg_Cultivation.json'],
 '85SV-079': ['story_1247_Wei_BerserkAppearance', 11, 'BattleSpeechBubbleDlg_Cultivation.json'],
 '85SV-080': ['story_1247_Wei_BerserkAppearance', 12, 'BattleSpeechBubbleDlg_Cultivation.json'],
 '85SV-081': ['story_1247_Wei_BerserkAppearance', 13, 'BattleSpeechBubbleDlg_Cultivation.json'],
 '85SV-082': ['story_1247_Wei_BerserkAppearance', 14, 'BattleSpeechBubbleDlg_Cultivation.json'],
 '85SV-091': ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 10, 'BattleSpeechBubbleDlg_Cultivation.json'],
 '85SV-093_4': ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 14, 'BattleSpeechBubbleDlg_Cultivation.json'],
 '85SV-094_4': ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 13, 'BattleSpeechBubbleDlg_Cultivation.json'],
 '9SV-BAT3-BR3-1-01': ['story_1327_MiddleFinger_fatherAppearance', 9, 'BattleSpeechBubbleDlg-a1c9p3.json'],
 '9SV-BAT3-BR3-2': ['story_1327_MiddleFinger_fatherAppearance', 9, 'BattleSpeechBubbleDlg-a1c9p3.json'],
 '9SV-BAT3-BR3-3': ['story_1327_MiddleFinger_fatherAppearance', 9, 'BattleSpeechBubbleDlg-a1c9p3.json']}
for _look,_action,_part in [['story_1327_MiddleFinger_fatherAppearance', 9, 2],
 ['story_1327_MiddleFinger_fatherAppearance', 9, 3],
 ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 9, 0],
 ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 9, 0],
 ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 9, 1],
 ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 9, 2],
 ['story_1327_MiddleFinger_fatherAppearance', 9, 0]]:
    for _motion_count in _VOICE_TRACKS['mapping'][_look]:
        if _motion_count[0]==_action:
            _motion_count[1]+=1
            _STORY_INDEX['looks'][_look][0][4]+=1
            break
    else:
        raise ValueError('战斗原声没有对应的动作')
for _key,(_look,_detail,_file) in _MOTION_BUBBLES.items():
    _shape=_STORY_INDEX['looks'][_look][0]
    _shape[6].setdefault(_file,{})[_key]=1
    _STORY_INDEX['contracts'][_look][3][_key]=[_detail]
    # The backup group uses the model number when there is no speaker ID.
    _STORY_EVENTS[('LLC_zh-CN/'+_file,_key)]=(_look,_shape[3] or _look.split('_')[1])

def shared_caption(file,key):
    info=_SHARED_LINES.get(key)
    if info and file=='LLC_zh-CN/'+info['file']:
        return '共用气泡 · '+' / '.join(info['owners'])
    return ''


def _active_lines(files,verified,look):
    blocked=(_TRANSITION_KEYS.difference(_STAGE_LINES.get(look,{})) if verified
             else _TRANSITION_KEYS.union(_SHARED_LINES, _SPEAKER_ONLY_KEYS, _MOTION_BUBBLES))
    if not blocked:return files
    return {name:{k:v for k,v in rows.items() if k not in blocked}
            for name,rows in files.items() if any(k not in blocked for k in rows)}


@lru_cache(maxsize=1)
def _script_captions():
    """Resolve unassigned dialogue only from pinned script, bank and display records.
    The backup representative is independent of which form the user opened."""
    import stock_audition as audio
    claims = {}
    for identity, stages in _STORY_INDEX['looks'].items():
        for stage in stages:
            look, model, _, owner = stage[:4]
            if (look not in audio._SCRIPT_SPEECH or look != 'story_'+model or not OWNER.fullmatch(owner) or
                    look in _VOICE_TRACKS['extra'] or look not in _STORY_INDEX['contracts']):
                continue
            for key, (bank, _) in audio._SCRIPT_SPEECH.get(look, {}).items():
                file, editor = audio._SCRIPT_BUBBLES.get(key, ('', None))
                if (editor or not file.startswith('LLC_zh-CN/BattleSpeechBubbleDlg') or
                        (file,key) in _STORY_EVENTS or _event_owner(key) or
                        key in _TRANSITION_KEYS or key in _SHARED_LINES or
                        key in audio.INDEX['reference_only'] or audio.INDEX['banks'].get(key) != bank):
                    continue
                claims.setdefault((file,key),set()).add((identity,look,owner))
    return {k:sorted(v,key=lambda item:(len(item[0]),item))
            for k,v in claims.items() if len({item[2] for item in v})==1}


def stock_reference(file, key):
    """Backup route. Shared lines use a stable representative instead of duplicating edits."""
    if key in _SHARED_LINES and not file.startswith("LLC_zh-CN/PersonalityVoiceDlg/Voice_"):
        require(shared_caption(file,key),"共用气泡文件不匹配，请核对汉化来源")
    speaker = _event_owner(key)
    if speaker in _STORY_INDEX['forms'].values():
        return speaker, speaker
    if not speaker and (file,key) not in _STORY_EVENTS:
        refs = _script_captions().get((file,key))
        if refs:
            return refs[0][0],refs[0][2]
    return _STORY_EVENTS.get((file,key),(speaker,speaker))


def _story_matches(entry, stage):
    return (entry and not entry.get('import_source') and not entry.get('missing_package_source')
            and entry.get('identity_id') == stage[0] and entry.get('appearance_name') == stage[1]
            and entry.get('asset_key') == stage[2] and bool(stage[2]))


def _motion(root, look):
    contract = _STORY_INDEX['contracts'].get(look)
    if contract:
        try:
            path = root/'Assets/runtime/story_native'/(look+'.bin')
            blob = existing(path,2*1024**2)
            if blob:
                from story_defaults import matches_motion_layout
                if matches_motion_layout(look,contract[0],hashlib.sha256(blob).hexdigest()):
                    return contract[1:]
        except (OSError,ValueError):
            pass
    return None,None,{}


def annotate_stories(catalog, aliases, data_root):
    """Before aliases are hidden, validate each physical model separately."""
    from stock_audition import annotate_personalities
    annotate_personalities(catalog)
    # Expose verified standalone alternates to the audition list only. Never
    # transfer a child's editable documents or combat state to the parent.
    linked={}
    for child,parent in aliases.items():
        if parent in catalog and child in catalog and child!=parent:
            linked.setdefault(parent,[]).append(child)
    for identity, stages in _STORY_INDEX['looks'].items():
        root = catalog.get(identity)
        if root:root.pop('audition_alternate',None)
        if not _story_matches(root, stages[0]):
            continue
        labels = []
        for index, stage in enumerate(stages,1):
            look, model, _, speaker, audio, ambiguous, files = stage
            entry = catalog.get(look)
            if not _story_matches(entry, stage) or (look != identity and aliases.get(look) != identity):
                continue
            attacks,timelines,refs = _motion(data_root,look)
            playback = _VOICE_TRACKS['mapping'].get(look,[]) if timelines is not None else []
            if look in _VOICE_TRACKS['extra'] and not playback:
                continue
            files=_active_lines(files,timelines is not None,look)
            common=[k for rows in files.values() for k in rows if k in _SHARED_LINES]
            ambiguous=max(0,ambiguous-sum(speaker in _SHARED_LINES[k]['declared'] for k in common))
            labels.append(dict(look=look, stage=index, owner=speaker, audio=audio, direct=len(refs),shared_count=len(common),
                               voice_motions=playback, shared_only=look in _VOICE_TRACKS['extra'],
                               bubbles=sum(map(len,files.values())), ambiguous=ambiguous,
                               paired=sum(sum(events.values()) for events in files.values()),
                               timelines=timelines, attacks=attacks))
        root['stock_tracks'] = labels
        siblings=linked.get(identity,[])
        if len(stages)==1 and len(siblings)==1 and labels and labels[0]['timelines'] is not None:
            child=siblings[0]
            child_stages=_STORY_INDEX['looks'].get(child,[])
            if len(child_stages)==1 and _story_matches(catalog[child],child_stages[0]):
                root['audition_alternate']=child


def misplaced_events(lang, expected):
    """A translated event moving or gaining a second path must not change two lines."""
    if not expected:
        return set()
    folder = lang/'LLC_zh-CN'
    require(_plain_directory(folder), '汉化目录无效')
    misplaced=set()
    for path in folder.glob('BattleSpeechBubbleDlg*.json'):
        for row in json.loads(existing(path))['dataList']:
            key=row.get('id')
            if key in expected and expected[key]!=path.name:
                misplaced.add(key)
    return misplaced


# Only display context for exact, already-editable lines. A trigger label never
# creates a text document or confirms that the game played a recording.
_SPEAKER_ONLY_KEYS = {'9SV-BAT16-19'}
_SPECIAL_SPEECH = {
    (owner,key): label
    for owner,label,keys in (
        ('1306','人格转为人偶',('9SV-BAT7-05',)),
        ('1306','选定目标模式',('9SV-BAT7-03', '9SV-BAT7-03-01')),
        ('1318','选定终结技',('9SV-BAT4-03',)),
        ('1319','装备特殊技能',('9SV-BAT16-09',)),
        ('1485','自动选定金钉',('10SV-142',)),
        ('1485','手动激活金钉',('10SV-143_b',)),
        ('1485','注视演出',('10SV-144',)),
        ('1522','低生命值对话',('10SV-089',)),
        ('1319','回合开始',('9SV-BAT16-08',)),
        ('1465','回合开始',('10SV-157', '10SV-158', '10SV-160')),
        ('1495','回合开始',('10SV-154', '10SV-155')),
        ('400040','回合开始',('952SV-101',)),
        ('1314','成功闪避',('9SV-BAT8-08',)),
        ('1336','赞叹环指父辈的作品',('9SV-BAT16-19',)),
        ('1466','回合开始',('10SV-145','10SV-146','10SV-148')),
        ('1474','特殊演示一',('10SV-010',)),
        ('1474','特殊演示二',('10SV-011',)),
        ('1484','胎盘破坏',('10SV-036-01',)),
        ('1506','助手阵亡',('10SV-118',)),
        ('1506','声援',('10SV-114_A','10SV-114_B')),
        ('1506','终结技一',('10SV-109','10SV-111','10SV-115')),
        ('1517','第二阶段登场',('10SV-067',)),
        ('1517','第二阶段台词',('10SV-067-01',)),
        ('1522','分段演示',('10SV-073','10SV-073-01','10SV-073-02',
                         '10SV-076_a','10SV-076_a-01','10SV-076_a-02',
                         '10SV-076_b','10SV-076_b-01','10SV-076_b-02','10SV-083','10SV-084')),
        ('10215','旋律人体艺术',('battle_special_10215_3',)),
        ('11016','形态支援请求',('battle_special_11016_11',)),
        ('400008','第二阶段开始',('9SV-BAT5-04',)),
    ) for key in keys
}


def story_documents(lang, identity, entry, root=None):
    stages = _STORY_INDEX['looks'].get(identity)
    require(stages and _story_matches(entry,stages[0]),'没有对应的原版外观记录')
    live = {item['look']:item['stage'] for item in entry.get('stock_tracks',[])}
    matched = {item['look'] for item in entry.get('stock_tracks',[]) if item['timelines'] is not None}
    require(identity in live,'外观目录已变更，请刷新')
    wanted = {}
    for stage in stages:
        look, _, _, owner, _, _, files = stage
        if look not in live:
            continue
        active=look in matched and (root is None or _motion(root,look)[1] is not None)
        for filename, keys in _active_lines(files,active,look).items():
            for key,audio in keys.items():
                if key in _MOTION_BUBBLES:
                    # Recheck the current table even if the editor was open before a rescan.
                    track, *duplicates = [t for t in entry['stock_tracks'] if t['look']==look]
                    if (duplicates or identity!=look or root is None or
                            type(track.get('stage')) is not int or track['stage']!=1 or
                            track.get('owner')!=owner or type(track.get('timelines')) is not int or
                            _motion(root,look)[1]!=track['timelines']):
                        continue

                record = wanted.setdefault(filename,{}).setdefault(key, (owner,audio,[],[]))
                record[2].append(str(live[look]))
                if look in matched:
                    motions=_STORY_INDEX['contracts'][look][3].get(key,[])
                    if key in _STAGE_LINES.get(look,{}):
                        record[3].append(_STAGE_LINES[look][key][1])
                    elif motions:
                        record[3].append(('阶段'+str(live[look])+' · ' if len(stages)>1 else '')+
                                         '动作 '+ '/'.join(map(str,motions)))
    # A script key is shared text, not evidence for a particular motion.
    # Revalidate the live model's contract on both read and commit.
    if root is not None:
        tracks = {t['look']:t for t in entry.get('stock_tracks',[])}
        for (file,key),refs in _script_captions().items():
            for editor,look,owner in refs:
                if editor!=identity or look not in matched:
                    continue
                track=tracks[look]
                if (track.get('owner')!=owner or type(track.get('stage')) is not int or
                        not 1<=track['stage']<=len(stages) or stages[track['stage']-1][0]!=look or
                        _motion(root,look)[1]!=track['timelines']):
                    continue
                name=Path(file).name
                wanted.setdefault(name,{})[key]=(owner,True,[str(live[look])],
                    ['脚本共用气泡 · '+owner+' · 同一台词的修改会影响共用形态'])
                break
    misplaced=misplaced_events(lang,{key:name for name,keys in wanted.items() for key in keys})
    docs = {}
    for name, keys in wanted.items():
        data = existing(lang/'LLC_zh-CN'/name)
        if data is None:
            continue
        rows = {}
        for item in json.loads(data)['dataList']:
            key = item.get('id')
            if key not in keys or key in misplaced:
                continue
            require(key not in rows and isinstance(item.get('dlg'),str),'气泡事件重复或文字异常 · '+key)
            owner,audio,parts,direct = keys[key]
            scope = '阶段'+'/'.join(parts)+' · 人物索引' if len(stages)>1 else '人物 '+owner
            if direct:
                scope = '、'.join(direct)
            elif len(parts)>1 or identity in _STORY_INDEX['forms']:
                scope = '人物共用 · '+owner
            if identity in _VOICE_TRACKS['extra']:
                require(direct and ('LLC_zh-CN/'+name,key) in _STORY_EVENTS,'共享事件已变化，请刷新')
                scope += ' · 共用气泡'
            common=shared_caption('LLC_zh-CN/'+name,key)
            if common:
                require(direct,'未能确认共用气泡的对应动作')
                scope=common+' · '+scope
            cue = _SPECIAL_SPEECH.get((owner,key))
            if cue and not common and len(parts)==1:
                scope += ' · '+cue
            kind = '语音与气泡' if audio else '气泡'
            rows[key] = dict(id=key,desc=' · '.join([scope,kind,str(item.get('desc') or key)]),dlg=item['dlg'])
        if rows:
            docs['LLC_zh-CN/'+name] = rows
    # A form uses the same speaker's gallery. Preserve separate files, even for matching IDs.
    speaker = _STORY_INDEX['forms'].get(identity)
    if speaker:
        for file, rows in documents(lang,speaker).items():
            if '/PersonalityVoiceDlg/' not in file:
                continue
            for key, row in rows.items():
                if key.lower().startswith(('battle_','battleentry_')):
                    docs.setdefault(file,{})[key] = dict(row,desc='人物共用 · '+row['desc'])
    return docs


def _mark_form_bubbles(root, lang, catalog, identity, docs):
    """Label only the same editable battle line, never merely the same speaker."""
    forms = _STORY_INDEX['forms']
    parent = forms.get(identity, identity)
    if parent not in forms.values():
        return
    import stock_audition as au
    if not au._matches(parent, catalog.get(parent)):
        return
    models = [f['name'] for f in au._PROFILES[parent][1:]]
    for look, speaker in forms.items():
        if speaker != parent or identity not in (look, parent):
            continue
        stages = _STORY_INDEX['looks'].get(look, ())
        entry = catalog.get(look)
        if (len(stages) != 1 or not _story_matches(entry, stages[0])
                or stages[0][3] != parent or stages[0][1] not in models):
            continue
        tracks = entry.get('stock_tracks')
        if not isinstance(tracks, list) or len(tracks) != 1 or not isinstance(tracks[0], dict):
            continue
        track = tracks[0]
        if (track.get('look') != look or track.get('owner') != parent
                or type(track.get('stage')) is not int or track['stage'] != 1
                or type(track.get('timelines')) is not int or track['timelines'] <= 0
                or _motion(root, look)[1] != track['timelines']):
            continue
        try:
            peer = (documents(lang, parent) if identity == look
                    else story_documents(lang, look, entry, root))
        except (ValueError, OSError, TypeError, KeyError):
            # An unavailable peer must not block the current editor.
            continue
        names = ['人格 ' + parent, '独立形态 ' + str(models.index(stages[0][1]) + 2)]
        for file, items in docs.items():
            if not file.startswith('LLC_zh-CN/BattleSpeechBubbleDlg'):
                continue
            for key in items.keys() & peer.get(file, {}).keys():
                row = items[key]
                if key in _SHARED_LINES or row['dlg'] != peer[file][key]['dlg']:
                    continue
                row['sharedOwners'] = names
                row['desc'] = '共用气泡 · ' + ' / '.join(names) + ' · 修改会同步 · ' + row['desc']


def files_for(store, identity, lang):
    require(isinstance(identity, str) and 0 < len(identity) < 128, '请选择一个外观')
    catalog = store.catalog_snapshot()[0]
    entry = catalog.get(identity)
    require(entry, '外观已移除，请刷新列表')
    if identity.startswith('story_WBImp_'):
        target, prior, docs, extra = mod_document(store.root, store.addon_root, lang, entry)
        current = current_personal(store.root,identity,prior,docs,extra[:4])
        bank_references(store.root, next(iter(docs.values())), extra[0], extra[4])
        author_references(entry, docs, extra[0])
        return target, prior, docs, extra, current, {}
    if identity.startswith('story_'):
        docs = story_documents(lang,identity,entry,store.root)
    else:
        require(OWNER.fullmatch(identity) and not entry.get('import_source'), '此外观没有可确认的人物台词编号')
        docs = documents(lang, identity)
    require(docs, '该人物在浮士德汉化中没有可定位的语音或气泡')
    _mark_form_bubbles(store.root, lang, catalog, identity, docs)
    target = lang/LAYER
    prior = existing(target)
    patch = json.loads(prior) if prior is not None else {}
    current, conflicts = stock_texts(lang, docs, patch)
    return target, prior, docs, None, current, conflicts


def edits(values):
    output = {}
    for (name, key), text in sorted(values.items()):
        output.setdefault(name, {'dataList': []})['dataList'].append(
            {'id':key,'changes':{'dlg':text},'action':'modified'})
    return output


def merge_stock(prior, docs, values):
    current = json.loads(prior) if prior is not None else {}
    for name, rows in docs.items():
        if name not in current:
            continue
        kept = []
        for row in current[name].get('dataList', []):
            if row['id'] in rows:
                row['changes'].pop('dlg', None)
            if row['changes']:
                kept.append(row)
        if kept:
            current[name]['dataList'] = kept
        else:
            current[name].pop('dataList', None)
            if not current[name]:
                del current[name]
    for name, diff in edits(values).items():
        target = current.setdefault(name, {}).setdefault('dataList', [])
        index = {row['id']:row for row in target}
        for row in diff['dataList']:
            if row['id'] in index:
                index[row['id']]['changes'].update(row['changes'])
            else:
                target.append(row)
    return encode(current)


def merge_mod(extra, values):
    owner, original, wav, _ = extra
    lines = {event:line for _,event,_,line in original}
    for (_, key), line in values.items():
        require(_framepack_owner(key) == owner and (not line or line == _battle_line(line)),
                '外观气泡仅支持单行、无首尾空格且不超过 4095 字节的文本')
        lines[key] = line
    result = ''.join(f'{owner}\t{key}\t{wav.get(key,"")}\t{line}\n'
                     for key,line in lines.items() if line or wav.get(key)).encode()
    require(len(result) <= MAX_MANIFEST, '外观台词总量超过 2 MB')
    return result


def dialogue_editor_page(html, docs, *, skills=False):
    """Customize only the private copy. Keep Faust's own filter, editor and save calls."""
    labels = {path:[[row['id'],row['desc']] for row in rows.values()]
              for path,rows in docs.items()}
    helper = r"""
function mosLine(e) {
    const field = /^root\/dataList\/\[(\d+)\]\/dlg$/.exec(e.p);
    if (!field) return "";
    const names = mosLine.names[state.currentRelative] || [];
    const item = names[Number(field[1])];
    return item ? (item[1] || item[0]).slice(0,120) : "";
}
function mosApplyText(raw) {
    const original = mosLine.names[state.currentRelative];
    const invalid = {ok:false,msg:"只能修改 dlg 文字，请保留原有行序、事件编号和说明。"};
    let doc;
    try { doc = JSON.parse(raw); }
    catch (_) { return {ok:false,msg:"JSON 格式错误，请检查引号和逗号。"}; }
    if (!original || !doc || Object.keys(doc).length !== 1 || !Array.isArray(doc.dataList) ||
        doc.dataList.length !== original.length) return invalid;
    for (const [i, row] of doc.dataList.entries()) {
        if (!row || Object.keys(row).length !== 3 || row.id !== original[i][0] ||
            row.desc !== original[i][1] || typeof row.dlg !== "string") return invalid;
    }
    return api.apply_raw_json(JSON.stringify(doc));
}
function mosReplaceText(from, to, all) {
    const query = from.trim().toLowerCase();
    const names = mosLine.names;
    const files = all ? Object.values(names) : [names[state.currentRelative]];
    if (!query || files.some(rows => !rows ||
        rows.some(pair => pair.some(value => value.toLowerCase().includes(query))))) {
        return {ok:false,msg:"替换也会影响编号或说明，请改用更长的词或逐句编辑。"};
    }
    return all ? api.replace_values(from,to) : api.replace_current_values(from,to);
}
mosLine.names = LABELS;
""".replace('LABELS', json.dumps(labels,ensure_ascii=True).replace('<',r'\u003c'))
    edits = [
        ('const applied = await api.apply_raw_json($("json-text").value);',
         'const applied = await mosApplyText($("json-text").value);'),
        ('const r = await api.apply_raw_json($("json-text").value);',
         'const r = await mosApplyText($("json-text").value);'),
        ('const r = await api.replace_values(from, to);','const r = await mosReplaceText(from, to, true);'),
        ('const r = await api.replace_current_values(from, to);','const r = await mosReplaceText(from, to, false);'),
        ('</head>', '''<style>
        .row .ebtn { width: 58px; min-height: 26px; color: #08151a; font-size: 12px; }
        .row .ebtn:hover { filter: brightness(1.2); }
        .row .ebtn:focus-visible { outline: 2px solid currentColor; outline-offset: -4px; }
        </style></head>'''),
        ('function makeRow(i, e) {', helper+'function makeRow(i, e) {'),
        ('k.textContent = "🔑 " + e.t;',
         'k.textContent = mosLine(e) ? "台词 · dlg" : (e.t === "desc" ? "场景" : e.t);'),
        ('if (e.i) {', 'if (e.i || !mosLine(e)) {'),
        ('ro.textContent = "[只读·id]";', 'ro.textContent = "只读";'),
        ('btn.textContent = "🔧";', '''btn.textContent = "编辑";
            btn.title = "编辑台词 · " + mosLine(e);
            btn.setAttribute("aria-label", btn.title);
            if (!e.v && !m) {
                v.textContent = "点击编辑填写台词";
                v.style.color = "var(--text-3, #94a3b8)";
            }'''),
        ('editCtx = { i, e };','if (!mosLine(e)) return;\n    editCtx = { i, e };'),
        ('$("edit-title").textContent = `编辑字段: ${e.t}`;',
         '$("edit-title").textContent = "编辑台词 · " + mosLine(e);'),
    ]
    for before,after in edits:
        if html.count(before)!=1:
            # Preserve the existing editor on other launcher revisions.
            return None
        if skills and not before.startswith('function makeRow'):
            after=after.replace('台词','名称').replace('场景','技能等级')
        html=html.replace(before,after,1)
    return html


def paired_lines(docs):
    """Only offer unique, same-speaker, same-event pairs inside this private editor."""
    by_event = {}
    for path, rows in docs.items():
        voice = re.fullmatch(r'LLC_zh-CN/PersonalityVoiceDlg/Voice_[^/\\]+_([1-9][0-9]{2,7})[A-Za-z]?\.json', path)
        if not voice and not re.fullmatch(r'LLC_zh-CN/BattleSpeechBubbleDlg(?:[-_][A-Za-z0-9_-]+)?\.json',path):
            continue
        for i, (key, row) in enumerate(rows.items()):
            if not EVENT.fullmatch(key) or not key.lower().startswith(('battle_', 'battleentry_')):
                continue
            owner = _event_owner(key)
            if not owner or (voice and owner != voice[1]) or row['id'] != key:
                continue
            by_event.setdefault(key, [[], []])[int(not voice)].append([path, i])
    return {key:[a[0], b[0]] for key,(a,b) in by_event.items() if len(a)==len(b)==1}


def pair_editor_page(html, docs):
    original = html
    pairs = paired_lines(docs)
    if not pairs:
        return html
    # This is a copy of Faust's form. Keep its normal file switching and saving behaviour.
    helper = r"""
const mosPairs = MOS_PAIRS;

function mosParts(text) {
    // Only unwrap a whole outer colour. Preserve whitespace and nested markup verbatim.
    return /^(<color=#[\da-fA-F]{6}(?:[\da-fA-F]{2})?>)([^<>]*)(<\/color>)$/.exec(text)
        || (!/[<>]/.test(text) ? [text,"",text,""] : null);
}

function mosDraft(ctx) {
    const value=$("edit-new").value;
    // A textarea renders both CRLF and CR as LF. Return the exact original for untouched text.
    const initial=ctx.mosColour?ctx.mosColour[2]:ctx.e.v;
    if (value===initial.replace(/\r\n?/g,"\n")) return ctx.e.v;
    if (!ctx.mosColour) return value;
    if (/[<>]/.test(value)) return null;
    return value ? ctx.mosColour[1]+value+ctx.mosColour[3] : "";
}

function mosPairControls(ctx, carried) {
    const box=$("mos-pair"), jump=$("mos-jump"), adopt=$("mos-adopt"), hint=$("mos-hint");
    const field=$("edit-new"), path=state.currentRelative;
    const colour=$("mos-colour"), reference=$("mos-source");
    colour.hidden=reference.hidden=true;
    colour.onclick=null;
    reference.textContent="";
    box.hidden=true;
    adopt.hidden=true;
    jump.onclick=adopt.onclick=null;
    hint.textContent="";
    const match=/^root\/dataList\/\[(\d+)\]\/dlg$/.exec(ctx.e.p);
    if (!match || state.mode!=="gui") return;
    const index=Number(match[1]), key=mosLine.names[path]?.[index]?.[0];
    const pair=mosPairs[key];
    if (!Array.isArray(pair)) return;
    const here=pair.findIndex(p=>p[0]===path && p[1]===index);
    if (here<0) return;
    const [dest,other]=pair[1-here];
    const label=here===0?"气泡":"语音字幕";
    const from=carried===null?null:mosParts(carried), to=mosParts(ctx.e.v);
    const canCopy=from && to && from[2].trim() && from[2]!==to[2];
    const scene=mosLine.names[pair[0][0]][pair[0][1]][1];
    $("edit-title").textContent=(here?"战斗气泡":"语音字幕")+" · "+(scene || key).slice(0,120);
    $("edit-path").textContent=key;
    $("edit-new-label").textContent="修改台词";
    if (here===1 && to?.[1]) {
        ctx.mosColour=to;
        $("edit-orig").textContent=field.value=to[2];
        $("edit-new-label").textContent="修改气泡文字 · 自动保留颜色";
        colour.hidden=false;
        colour.onclick=()=>{
            if (editCtx!==ctx) return;
            field.value=mosDraft(ctx)===ctx.e.v?ctx.e.v:field.value?to[1]+field.value+to[3]:"";
            ctx.mosColour=null;
            colour.hidden=true;
            $("edit-orig").textContent=ctx.e.v;
            $("edit-new-label").textContent="修改气泡文字和颜色标签";
            field.focus();
        };
    }
    box.hidden=false;
    jump.textContent="转到对应"+label;
    hint.textContent=canCopy?"采用后只填入草稿，确认后再保存。":"只切换位置，文字分别保存。";
    if (canCopy) {
        reference.hidden=false;
        reference.textContent=label+"原文  "+from[2];
        adopt.hidden=false;
        adopt.textContent="采用"+label+"文字";
        adopt.onclick=()=>{
            if (editCtx!==ctx || path!==state.currentRelative) return;
            if (mosDraft(ctx)!==ctx.e.v) {hint.textContent="已有草稿，未覆盖。";return;}
            field.value=ctx.mosColour?from[2]:to[1]+from[2]+to[3];
            field.focus();
            hint.textContent="已填入草稿。保存修改后，请保存当前文件。";
        };
    }
    jump.onclick=async()=>{
        if (editCtx!==ctx || box.inert || path!==state.currentRelative) return;
        if (mosDraft(ctx)!==ctx.e.v) {hint.textContent="请先保存或取消本句修改。";return;}
        if (state.unsavedCount || $("btn-save").disabled) {
            hint.textContent="请先保存当前文件，再切换。";return;
        }
        if (state.treeFilterMode==="value" && state.treeFilter) {
            hint.textContent="请先清空左侧的全文搜索。";return;
        }
        if (state.fetching) {hint.textContent="列表仍在加载，请稍后再试。";return;}
        const overlay=$("edit-overlay");
        overlay.firstElementChild.inert=true;
        box.inert=true;
        hint.textContent="正在定位…";
        try {
            const raw=await api.get_raw_json();
            const source=raw.ok && JSON.parse(raw.text).dataList[index];
            if (source?.id!==key || source.dlg!==ctx.e.v || editCtx!==ctx || state.currentRelative!==path)
                throw Error();
            if (!await openFile({path:dest,mosPair:true})) {
                hint.textContent="未切换。请检查文件并保存当前修改。";return;
            }
            const view=await api.get_raw_json();
            const target=view.ok && JSON.parse(view.text).dataList[other];
            const pos=state.entries?.findIndex(e=>e?.p==="root/dataList/["+other+"]/dlg") ?? -1;
            if (editCtx!==ctx || state.currentRelative!==dest || target?.id!==key ||
                pos<0 || state.entries[pos].v!==target.dlg || state.entries[pos].i) throw Error();
            $("list").scrollTop=Math.max(0,pos-3)*ROW_H;
            renderVisible();
            overlay.firstElementChild.inert=box.inert=false;
            openEditDialog(pos,state.entries[pos],source.dlg);
        } catch (_) {
            if (editCtx===ctx) {
                editCtx=null;
                overlay.classList.remove("show");
                showToast("无法核对同一事件，请重新打开文件。",true);
            }
        } finally {
            overlay.firstElementChild.inert=box.inert=false;
        }
    };
}

""".replace('MOS_PAIRS',json.dumps(pairs,ensure_ascii=True).replace('<',r'\u003c'))
    changes = [
        ('<div class="m-path" id="edit-path"></div>', '''<div class="m-path" id="edit-path"></div>
          <div id="mos-pair" hidden>
            <button type="button" class="btn" id="mos-jump"></button>
            <button type="button" class="btn" id="mos-adopt" hidden></button>
            <button type="button" class="btn" id="mos-colour" hidden>显示颜色标签</button>
            <span id="mos-hint" role="status"></span>
            <div id="mos-source" hidden></div>
          </div>'''),
        ('</head>', '''<style>
          #mos-pair:not([hidden]) {display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:6px 0 10px}
          #mos-pair button[hidden] {display:none}
          #mos-pair button {font-size:12px;min-height:30px;padding:4px 12px}
          #mos-pair button:focus-visible {outline:2px solid currentColor}
          #mos-hint {font-size:12px;color:var(--text-2,#cbd5e1);flex:1 1 170px}
          #mos-source {flex-basis:100%;font-size:13px;line-height:1.5;color:#b9dfef;white-space:pre-wrap;overflow-wrap:anywhere;max-height:74px;overflow:auto}
          #mos-adopt {background:#18624f;color:#fff}
          #edit-overlay .m-path {overflow-wrap:anywhere}
        </style></head>'''),
        ('function openEditDialog(i, e) {', helper+'function openEditDialog(i, e, carried=null) {'),
        ('$("edit-new").value = e.v;', '$("edit-new").value = e.v;\n    mosPairControls(editCtx,carried);'),
        ('    const r = await api.set_value(editCtx.e.p, $("edit-new").value);',
         '''    const draft=mosDraft(editCtx);
    if (draft===null) {
        $("mos-hint").textContent="请先显示颜色标签，再编辑格式。";
        return;
    }
    const r = await api.set_value(editCtx.e.p, draft);'''),
        ('    if (u.count > 0) {', '    if (node.mosPair && u.count !== 0) return false;\n    if (u.count > 0) {'),
        ('    fetchMore(true);', '    return fetchMore(true);'),
        ('        resetList(false);\n        await refreshTree(true);',
         '        await resetList(false);\n        await refreshTree(true);'),
        ('    setStatus(`已加载: ${node.path}`);', '    setStatus(`已加载: ${node.path}`);'+'\n    return true;'),
    ]
    for old,new in changes:
        if '\r\n' in original and '\n' in old:
            old = old.replace('\n','\r\n')
        if html.count(old)!=1:
            return original
        html = html.replace(old,new,1)
    return html


def prepare(editor, launcher, docs, current, mod, title, hidden=0, *, skills=False):
    exe = launcher / EXE
    template = existing(launcher/PAGE)
    require(plain_file(exe) and exe.resolve()==exe and template and _plain_directory(launcher/'_internal'),
            '请从浮士德启动器安装目录打开工作台，未找到自定义汉化工具')
    html = template.decode('utf8')
    require(html.count(FOCUS) == 1 and 'async function openFile(node)' in html, '自定义汉化工具已更新，需要重新适配')
    shutil.copyfile(exe, editor / EXE)
    require(hashlib.sha256(exe.read_bytes()).digest() == hashlib.sha256((editor/EXE).read_bytes()).digest(),
            '启动器更新中，请稍后重试')
    # Keep the tool's packaged Python dependencies, never copy user configuration or addons.
    from concurrent.futures import ThreadPoolExecutor
    pending = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        def queue(src, dst):
            require(plain_file(Path(src)), '启动器依赖不是普通文件')
            pending.append(pool.submit(shutil.copyfile, src, dst))
            return dst
        def check_folder(src, names):
            require(_plain_directory(Path(src)), '启动器依赖目录无效')
            return ()
        shutil.copytree(launcher/'_internal',editor/'_internal',copy_function=queue,ignore=check_folder)
        for job in pending:
            job.result()
    (editor/'assets/images').mkdir(parents=True, exist_ok=True)
    lang = editor/'lang'
    for name, rows in docs.items():
        path = lang / name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(encode({'dataList':[{k:v for k,v in row.items() if k not in ('reference_only','sharedOwners')} for row in rows.values()]}))
    (lang/'changes.json').write_bytes(encode(edits(current)))
    first = json.dumps(next(iter(docs)),ensure_ascii=True).replace('<',r'\u003c')
    hint = ('仅此模组外观 · 语音字幕与气泡共用 dlg。撤销个人改写后跟随当前外观和语音包，作者参考不会自动发布' if mod else
            '仅当前人物 · Voice 为语音字幕，BattleSpeechBubble 为气泡')
    if not skills and not mod and any((file,key) in _STORY_EVENTS for file,rows in docs.items() for key in rows):
        hint='编辑语音字幕与气泡，录音不变。使用相同事件的形态共用改词，未确认归属的剧情事件不列出'
    if skills and mod:
        hint='仅改当前模组外观的技能名。按技能和等级保存，保留原图标。撤销后恢复作者名称'
    elif skills:
        hint='原版技能名 · 所有等级共用名称。名称固定，不随外观切换。保存后请在工作台「准备状态」确认写入'
    if hidden:
        hint += f" · 已隐藏 {hidden} 句重叠修改，请在浮士德中处理冲突"
    focus = """
    if (window.mosStarted) return;
    window.mosStarted = true;
    const subject = document.querySelector("aside .panel-title span");
    subject.textContent = SUBJECT;
    subject.title = subject.textContent;
    subject.style.cssText="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;";
    $("layers").parentElement.querySelectorAll("#layers, #layer-new, #layer-add").forEach(e => e.hidden = true);
    $("layers").style.display = "none";
    const notice = $("layers").previousElementSibling;
    notice.textContent = 'HINT · 修改 dlg，保存当前文件后关闭窗口同步。';
    notice.style.cssText='white-space:normal;line-height:1.7;display:block;height:auto;font-size:13px;';
    $("layer-new").parentElement.hidden = true;
    state.treeCollapsed = new Set();
    await openFile({path:FIRST});
    """.replace('HINT', hint).replace('FIRST', first).replace('SUBJECT',json.dumps(title,ensure_ascii=True).replace('<',r'\u003c'))
    require(plain_file(editor/PAGE) and (editor/PAGE).resolve()==editor/PAGE and
            (editor/PAGE).read_bytes()==template, '编辑器页面路径无效或内容已变化')
    html = html.replace('esc(node.name)', """esc(node.name.replace(/^Voice_/, '语音字幕 · ').replace(/^BattleSpeechBubbleDlg/, '战斗气泡 '))""")
    html = html.replace(FOCUS,focus)
    page=dialogue_editor_page(html,docs,skills=True) if skills else dialogue_editor_page(html,docs)
    require(not skills or page,'自定义汉化已更新，技能名编辑暂不可用')
    if page and not (skills or mod or hidden):
        page=pair_editor_page(page,docs)
    (editor/PAGE).write_text(page or html,'utf8')


# Text changes live outside the model directory. Package IDs survive launcher reinstalls.
def personal_file(root, package_id, look, owner):
    require(re.fullmatch('[0-9a-f]{32}', package_id) and LOOK.fullmatch(look) and OWNER.fullmatch(owner),
            '台词归属无效')
    path = root/'DialogueHistory'/'Overrides'/f'{package_id}-{look}-{owner}.json'
    require(path.resolve() == path.absolute(), '个人台词目录无效')
    return path


def personal_values(raw, package_id, look, owner):
    if raw is None:
        return {}
    item = json.loads(raw)
    require(isinstance(item, dict) and item.get('schema') == 1 and
            item.get('scope') == [package_id, look, owner] and isinstance(item.get('lines'),dict),
            '个人台词与外观不匹配')
    require(isinstance(item.get('defaults'),dict) and item['defaults'].keys()==item['lines'].keys(),
            '个人台词原文记录无效')
    for event, text in item['lines'].items():
        original=item['defaults'][event]
        require(event == event.lower() and _framepack_owner(event) == owner and isinstance(text,str)
                and (not text or text == _battle_line(text)) and isinstance(original,str)
                and (not original or original == _battle_line(original)), '个人台词格式无效')
    return item['lines']


def personal_bytes(package_id, look, owner, lines, defaults):
    data = encode(dict(schema=1, scope=[package_id, look, owner], lines=lines,defaults=defaults,defaults_source='model'))
    require(len(data) <= 8*1024*1024, '个人台词记录过大')
    personal_values(data, package_id, look, owner)
    return data


def legacy_edits(root, package_id, look, owner, prior, model_file):
    # A 2.0.7 history entry is usable only along the exact saved-file chain.
    import base64
    from framepack_dialogue import parse_manifest
    history = root/'DialogueHistory'
    if not prior or not _plain_directory(history) or history.resolve()!=history:
        return {}, {}
    def captions(blob):
        return {key:line for speaker,key,_,line in parse_manifest(blob) if speaker==owner}
    base = final = captions(prior)
    current = hashlib.sha256(prior).hexdigest()
    for path in sorted(history.glob('[0-9]*.json'),reverse=True):
        if not path.stem.isdecimal():
            continue
        try:
            item = json.loads(existing(path,33554432))
        except (ValueError,TypeError,OSError):
            continue
        if not isinstance(item,dict) or item.get('written')!=current or item.get('appearance')!='story_'+look:
            continue
        model = item.get('model')
        if 'personal' in item or not isinstance(model,list) or model[1:]!=[package_id,model_file]:
            continue
        blob = base64.b64decode(item['previous'],validate=True) if item['previous'] is not None else b''
        base = captions(blob)
        if not blob:
            break
        current = hashlib.sha256(blob).hexdigest()
    changed = {k:final.get(k,'') for k in base.keys() | final.keys() if base.get(k,'')!=final.get(k,'')}
    return changed, {key:base.get(key,'') for key in changed}


def model_defaults(root, look, package_id, owner, prior, raw, model=None):
    """Recover pre-2.0.10 bank fallbacks only from an exact chain of saved edits."""
    import base64
    from framepack_dialogue import parse_manifest
    item = json.loads(raw)
    defaults = item['defaults'].copy()
    history = root/'DialogueHistory'
    if (item.get('defaults_source') == 'model' or prior is None or
            not _plain_directory(history) or history.resolve()!=history):
        return defaults
    if model is None:
        cfg = root/'Assets/ImportedSkins'/(look+'.cfg')
        config = (existing(cfg,1048576) or b'').decode('ascii').splitlines()
        if not imported_config_shape(config):
            return defaults
        # Reinstalling creates a new library ID. The verified package ID and bundle survive.
        model = (None,package_id,config[3])
    active = item['lines']
    current = {k:v for s,k,_,v in parse_manifest(prior) if s==owner}
    # 2.0.9 also left a published fallback behind when a user reset the last edit.
    pending = {k for k,v in defaults.items() if v} | {k for k,v in current.items() if v and k not in active}
    for path in sorted(history.glob('[0-9]*.json'), reverse=True):
        if not pending:
            break
        if not path.stem.isdecimal():
            continue
        try:
            rec = json.loads(existing(path,33554432))
            if not isinstance(rec,dict) or rec.get('appearance') != 'story_'+look or rec.get('filename') != look+'.voice.tsv':
                continue
            note, ref = rec.get('personal'), rec.get('model')
            if (not isinstance(ref,list) or len(ref)!=3 or ref[1]!=package_id
                    or ref[2]!=model[2] or (model[0] is not None and ref[0]!=model[0])
                    or not isinstance(note,dict) or note.get('owner')!=owner
                    or rec.get('written')!=hashlib.sha256(prior).hexdigest()
                    or note.get('written')!=hashlib.sha256(raw).hexdigest()):
                continue
            old = base64.b64decode(note['previous'],validate=True) if note['previous'] is not None else None
            older = personal_values(old,package_id,look,owner)
            prev = base64.b64decode(rec['previous'],validate=True) if rec['previous'] is not None else b''
            rows = parse_manifest(prev)
            if rows and rows[0][0]!=owner:
                break
        except (KeyError,TypeError,AttributeError,ValueError,OSError,RecursionError):
            continue
        original = {key:line for _,key,_,line in rows}
        old_item = json.loads(old) if old else {}
        for key in tuple(pending):
            if key in active:
                if current.get(key,'') != active[key]:
                    pending.remove(key)
                elif key not in older and not original.get(key):
                    # The first proven write had no underlying model caption.
                    defaults[key] = ''
                    pending.remove(key)
            elif key in older:
                if current.get(key,'') != old_item['defaults'][key]:
                    pending.remove(key)
            elif current.get(key,'') != original.get(key,''):
                pending.remove(key)
        if not old or not pending:
            break
        if old_item.get('defaults_source') == 'model':
            break
        current, active = original, older
        prior, raw, model = prev, old, ref
    return defaults


def current_personal(root, identity, prior, docs, extra):
    owner, _, _, model = extra
    look, package_id = identity[6:], model[1]
    raw = existing(personal_file(root,package_id,look,owner))
    if raw is None:
        changes, defaults = legacy_edits(root,package_id,look,owner,prior,model[2])
    else:
        changes = personal_values(raw,package_id,look,owner)
        defaults = model_defaults(root,look,package_id,owner,prior,raw,model)
        residues = defaults.keys() - changes.keys()
        if residues:
            rows, = docs.values()
            # Keep open/close read-only. The next successful save removes proven residues.
            for key in residues:
                rows[key]['dlg'] = ''
            extra[1][:] = [(s,k,w,'' if k in residues else v) for s,k,w,v in extra[1]]
    name, = docs
    for key, text in changes.items():
        row = docs[name].setdefault(key,dict(id=key,desc=key,dlg=''))
        require(row['dlg']==text or not text, '外观台词表与个人修改不一致，请重新导入对应原包')
        row['dlg'] = defaults[key]
    return {(name,key):text for key,text in changes.items()}


def reapply_personal(root, package_id, entry, data, *, previous=None, pending=None, voice_policy=None):
    """Merge captions by event only. Never carry audio or unedited author rows across builds."""
    from framepack_dialogue import parse_manifest
    look = entry['appearance_name']
    require(LOOK.fullmatch(look) and entry['identity_id']=='story_'+look, '外观编号不一致')
    rows = parse_manifest(data)
    owner = rows[0][0] if rows else str((entry.get('private_declaration') or {}).get('personality',''))
    if not owner:
        # During import the binding table can still name the previous voice pack.
        policy = voice_policy if pending is not None else entry.get('imported_voice')
        if not previous and not any((root/'DialogueHistory/Overrides').glob(f'{package_id}-{look}-*.json')):
            return data
        links = voice_binding(root, look)
        if links and binding_matches(links, policy):
            owner = links[0][0]
    if not OWNER.fullmatch(owner):
        return data
    path = personal_file(root,package_id,look,owner)
    raw = existing(path)
    changes = personal_values(raw,package_id,look,owner)
    if raw is None and previous and pending is not None:
        cfg = root/'Assets/ImportedSkins'/(look+'.cfg')
        lines = (existing(cfg,1048576) or b'').decode('ascii').splitlines()
        if imported_config_shape(lines):
            changes, _ = legacy_edits(root,package_id,look,owner,previous,lines[3])
    if not changes:
        return data
    if pending is not None:
        author = {event:line for _,event,_,line in rows}
        defaults = {key:author.get(key,'') for key in changes}
        pending[path] = personal_bytes(package_id,look,owner,changes,defaults)
    audio = {key:filename for _,key,filename,_ in rows}
    return merge_mod((owner,rows,audio,None), {('',key):line for key,line in changes.items()})


class _PairCommitted(ValueError):
    """Both writes are visible despite a late I/O error."""


def write_pair(target, content, layer, old, new, *, expected, label):
    """Publish under the caller's save lock. Stage before changing the private overrides."""
    layer.parent.mkdir(parents=True,exist_ok=True)
    require(layer.resolve()==layer and _plain_directory(layer.parent),'个人记录目录无效')
    require(target.resolve()==target and _plain_directory(target.parent),'外观资料目录无效')
    staged = tempfile.NamedTemporaryFile(dir=target.parent,prefix='.mos-edit-',delete=False)
    temp = Path(staged.name)
    try:
        with staged:
            staged.write(content)
        require(existing(target)==expected and existing(layer)==old, label+'或个人记录已变化，请重新打开')
        publishing = False
        try:
            write(layer,new)
            require(existing(layer)==new,'个人记录刚被其他工具修改，请重新打开')
            require(existing(target)==expected,label+'刚被其他工具修改，已保留新内容，请重新打开')
            publishing = True
            os.replace(temp,target)
            require(existing(target)==content and existing(layer)==new,'写入后资料发生变化')
        except BaseException as cause:
            # The rename may have succeeded before a late error reached Python.
            # Never revert only the private half of a published pair.
            if publishing and not os.path.lexists(temp):
                if existing(target)==content and existing(layer)==new:
                    raise _PairCommitted('两个'+label+'文件均已写入，但系统返回异常。请关闭后重新打开核对') from cause
                raise ValueError(label+'写入后资料已变化，已保留历史记录，请核对') from cause
            try:
                current = existing(layer)
                if current != old:
                    require(current==new,'个人记录已被其他工具修改')
                    if old is None:
                        layer.unlink()
                    else:
                        write(layer,old)
                    require(existing(layer)==old,'个人记录回退后发生变化')
            except (OSError,ValueError) as exc:
                try:
                    restored = existing(layer)==old and existing(target)==expected
                except (OSError,ValueError):
                    restored = False
                if restored:
                    raise ValueError(label+'未保存。系统返回异常，已核对并恢复原内容') from cause
                raise ValueError('个人'+label+'记录无法回退，已保留历史记录，请核对后再操作 · '+str(exc)) from cause
            raise
    finally:
        temp.unlink(missing_ok=True)


def backup_captions(root,folder,pkg):
    """Keep the original for touched lines so resetting an edit survives an older backup."""
    saved = {}
    for identity in pkg['identities']:
        look = identity[6:]
        target = folder/(look+'.voice.tsv')
        if not LOOK.fullmatch(look) or not target.is_file():
            continue
        rows = read_manifest(target)
        if not rows:
            continue
        owner = rows[0][0]
        raw = existing(personal_file(root,pkg['id'],look,owner))
        changes = personal_values(raw,pkg['id'],look,owner)
        if raw is not None:
            defaults = model_defaults(root,look,pkg['id'],owner,target.read_bytes(),raw)
            if defaults:
                # Mark proven stale captions as resettable in the backup index only.
                original = {key:line for _,key,_,line in rows}
                for key in defaults.keys()-changes.keys():
                    changes[key] = original[key]
                saved[look] = json.loads(personal_bytes(pkg['id'],look,owner,changes,defaults))
    return saved


def overlay_restored(root, folder, pkg, entries, hashes, saved):
    """Only modify a staged, verified copy. The content-addressed archive stays read-only."""
    for identity in pkg['identities']:
        if not identity.startswith('story_WBImp_'):
            continue
        entry = entries[identity]
        look = identity[6:]
        require(entry['identity_id']==identity and entry.get('appearance_name')==look, '备份外观编号不一致')
        target = folder/(identity[6:]+'.voice.tsv')
        prior = existing(target,MAX_MANIFEST) or b''
        original = prior
        if look in saved:
            rows = read_manifest(target)
            require(rows, '备份台词缺少对应外观')
            owner = rows[0][0]
            old = personal_values(encode(saved[look]),pkg['id'],look,owner)
            raw = existing(personal_file(root,pkg['id'],look,owner))
            if raw is not None:
                live = personal_values(raw,pkg['id'],look,owner)
                audio = {event:wav for _,event,wav,_ in rows}
                original_defaults = model_defaults(root,look,pkg['id'],owner,prior,encode(saved[look]))
                reset = {('',key):original_defaults[key] for key in original_defaults.keys()-live.keys()}
                original = merge_mod((owner,rows,audio,None),reset)
        elif prior and (rows := read_manifest(target)):
            # Older backups omitted the index entry after the last reset.
            owner = rows[0][0]
            # Match the exact old empty layer hash at backup time, not today's personal edits.
            empty = encode(dict(schema=1,scope=[pkg['id'],look,owner],lines={},defaults={}))
            stale = model_defaults(root,look,pkg['id'],owner,prior,empty)
            if stale:
                audio = {event:wav for _,event,wav,_ in rows}
                original = merge_mod((owner,rows,audio,None), {('',key):'' for key in stale})
        updated = reapply_personal(root,pkg['id'],entry,original)
        if updated != prior:
            write(target,updated)
            hashes[target.name] = hashlib.sha256(updated).hexdigest()
    from import_packages import encode_index
    return hashlib.sha256(encode_index(hashes)).hexdigest()


def _single_line(before, focus):
    _,_,docs,extra,current,conflicts=before
    file,key=focus
    require(not extra and key in docs.get(file,{}) and focus not in conflicts,
            '台词来源已变化或存在冲突，请重新打开试听')
    return {file:{key:docs[file][key]}},({focus:current[focus]} if focus in current else {})


def commit(store, identity, before, editor, *, focus=None):
    target, prior, docs, extra, current, conflicts = before
    if focus is not None:
        docs,_=_single_line(before,focus)
    lang = editor/'lang'
    raw = existing(lang/'changes.json')
    require(raw is not None, '缺少修改记录，已保留工作副本')
    patch = json.loads(raw)
    values = layer_values(patch, docs)
    if focus is not None:
        file,key=focus
        require(set(patch)<={file} and all(isinstance(item,dict) and item.get('id')==key
                and set(item)<={'id','changes','action'} and item.get('action','modified')=='modified'
                and set(item['changes'])=={'dlg'}
                for item in patch.get(file,{}).get('dataList',[])),
                '只允许修改所选的一句台词')
    require(patch == edits(values) or
            (set(patch) <= set(docs) and all(set(obj)=={'dataList'} and
            all(set(r['changes'])=={'dlg'} and r['id'] in docs[name] for r in obj['dataList'])
            for name,obj in patch.items())), '请只修改 dlg 文本，事件 ID 和描述不参与同步')
    if focus is not None:
        # An empty patch restores the selected sentence only.
        values={**{k:v for k,v in current.items() if k!=focus},**values}
    return _commit_values(store, identity, before, values, FileLock(store.root/'workbench-save.lock'))


def _commit_values(store, identity, before, values, save_lock):
    """Shared history, default restoration and atomic publication for both editors."""
    target, prior, docs, extra, current, conflicts = before
    require(not conflicts.keys() & values.keys(), '该句已有其他汉化层修改，请先在浮士德汉化工具中处理冲突')
    changed = {key for key in current.keys() | values.keys() if current.get(key)!=values.get(key)}
    if not changed:
        return {'count':0,'message':'已关闭自定义汉化，台词没有变化'}
    require(all('\x00' not in text and len(text.encode('utf8'))<=65536 for text in values.values()),
            '台词过长或含有无效字符')
    if extra:
        effective = dict(values)
        for name, key in current.keys() - values.keys():
            effective[name,key] = published_default(docs[name][key])
        updated = merge_mod(extra[:4],effective)
    else:
        updated = merge_stock(prior,docs,values)
    with save_lock:
        require(files_for(store, identity, store.addon_root.parent.parent/'lang') == before,
                '编辑期间外观或汉化发生变化，未覆盖新内容')
        recovery = store.root/'DialogueHistory'
        recovery.mkdir(exist_ok=True)
        require(recovery.resolve()==recovery,'历史目录无效')
        import base64
        record = dict(appearance=identity, filename=target.name, model=extra[3] if extra else None, previous=base64.b64encode(prior).decode()
                      if prior is not None else None, written=hashlib.sha256(updated).hexdigest())
        if extra:
            owner, _, _, model = extra[:4]
            package_id, look = model[1], identity[6:]
            layer = personal_file(store.root,package_id,look,owner)
            old = existing(layer)
            lines = {key:text for (_,key),text in values.items()}
            defaults = {key:published_default(docs[name][key]) for name,key in values}
            new = personal_bytes(package_id,look,owner,lines,defaults)
            record['personal'] = dict(owner=owner, previous=base64.b64encode(old).decode() if old is not None else None,
                                      written=hashlib.sha256(new).hexdigest())
        write(recovery/(str(time.time_ns())+'.json'),encode(record))
        require(existing(target)==prior,'台词刚刚发生变化，请重新打开')
        if not extra:
            write(target, updated)
        else:
            try:
                write_pair(target,updated,layer,old,new,expected=prior,label='台词')
            except _PairCommitted as warning:
                try:
                    signal_runtime(store.root)
                except OSError as exc:
                    raise ValueError(str(warning)+'。刷新通知也未成功，请重启后核对') from exc
                raise
            try:
                signal_runtime(store.root)
            except OSError:
                return {'count':len(changed),'message':'台词已保存，刷新通知失败，请重启工作台'}
    return {'count':len(changed),'message':f'已同步 {len(changed)} 句至'+('当前模组外观' if extra else '浮士德汉化 · MirrorOfSkin')}


def stage_voices(folder, destination, owner, events, *, budget=64*1024**2):
    """Copy only declared, verified WAVs. A missing clip must not block text editing."""
    from framepack_dialogue import MAX_WAV, WAV_NAME, _valid_wav
    names = {}
    result = {}
    for event, filename in events.items():
        if not filename or _framepack_owner(event) != owner:
            continue
        result[event] = None
        if not WAV_NAME.fullmatch(filename):
            continue
        if filename not in names:
            names[filename] = None
            source = folder/filename
            try:
                if not plain_file(source) or source.stat().st_size > budget:
                    continue
                data = existing(source, MAX_WAV)
                if (not data or len(data) > budget or hashlib.sha256(data).hexdigest() != filename[:-4]
                        or not _valid_wav(data, require_signal=True)):
                    continue
                dest = destination/filename
                with dest.open('xb') as stream:
                    stream.write(data)
                budget -= len(data)
                names[filename] = destination.name + '/' + filename
            except (OSError, ValueError):
                continue
        result[event] = names[filename]
    return result


def audition_page(html, directory, before):
    """Decorate only the per-look private Faust page. Leave its JSON and saving API alone."""
    target, _, docs, extra = before[:4]
    if not extra or len(docs) != 1 or not any(extra[2].values()):
        return html
    anchors = ['function makeRow(i, e) {', 'btn.textContent = "编辑";',
               '$("edit-title").textContent = "编辑台词 · " + mosLine(e);',
               '<div class="m-path" id="edit-path"></div>', '</head>']
    if any(html.count(anchor) != 1 for anchor in anchors):
        return html
    label, rows = next(iter(docs.items()))
    clips = stage_voices(target.parent, directory, extra[0], extra[2])
    if not clips:
        return html
    # Paths in the raw document remain stable when the launcher filters or collapses rows.
    by_path = {'root/dataList/['+str(i)+']/dlg': clips[key]
               for i,key in enumerate(rows) if key in clips}
    config = json.dumps([label, by_path], ensure_ascii=True).replace('<',r'\u003c')
    script = r"""
const [mosAudioFile, mosClips] = MOS_CLIPS;
function mosClip(e) {
    if (state.currentRelative === mosAudioFile && Object.prototype.hasOwnProperty.call(mosClips,e.p))
        return mosClips[e.p];
}
const mosPlayer = $("mos-audition");
function mosStopClip() {
    const audio = mosPlayer.querySelector("audio");
    if (audio) {
        audio.pause();
        audio.removeAttribute("src");
        audio.load();
    }
    mosPlayer.replaceChildren();
    mosPlayer.hidden = true;
}
function mosOpenClip(e) {
    mosStopClip();
    const src = mosClip(e);
    if (src === undefined) return;
    mosPlayer.hidden = false;
    const hint = document.createElement("span");
    hint.textContent = "当前外观 · 试听";
    mosPlayer.append(hint);
    const unavailable = "此录音暂不可试听，仍可编辑台词";
    if (!src) {
        hint.textContent = unavailable;
        return;
    }
    const audio = document.createElement("audio");
    audio.controls = true;
    audio.preload = "metadata";
    audio.setAttribute("aria-label", "试听当前外观的这句语音");
    audio.addEventListener("error", () => {
        if (audio.parentNode === mosPlayer) {
            audio.remove();
            hint.textContent = unavailable;
        }
    });
    mosPlayer.append(audio);
    audio.src = src;
}
new MutationObserver(() => {
    if (!$("edit-overlay").classList.contains("show")) mosStopClip();
}).observe($("edit-overlay"), {attributes:true, attributeFilter:["class"]});
window.addEventListener("pagehide", mosStopClip);
""".replace('MOS_CLIPS', config)
    style = """<style>
#mos-audition:not([hidden]) {display:flex;align-items:center;gap:12px;margin:6px 0 10px;
    color:var(--text-2,#cbd5e1);font-size:12px;}
#mos-audition audio {width:min(430px,65%);height:34px;}
#edit-overlay .modal {max-height:92vh;overflow-y:auto;}
</style>"""
    return (html.replace(anchors[0],script + anchors[0])
            .replace(anchors[1],anchors[1] + '\n            if (mosClip(e)) k.textContent = "♪ 语音 · 可试听";')
            .replace(anchors[2],anchors[2] + '\n    mosOpenClip(e);')
            .replace(anchors[3],anchors[3] + '\n        <div id="mos-audition" hidden></div>')
            .replace(anchors[4],style + anchors[4]))



def edit(store, identity, spawn, forget, *, skills=False, focus=None):
    require(focus is None or (not skills and not identity.startswith('story_WBImp_')),'单句入口只支持原版外观')
    fetch,save=files_for,commit
    if skills and isinstance(identity,str) and identity.startswith('story_WBImp_'):
        from mod_skill_names import files_for as fetch,commit as save
    elif skills:
        from skill_names import files_for as fetch,commit as save
    root = store.root
    launcher = store.addon_root.parent.parent
    with FileLock(root/'mos-dialogue.lock',timeout=.2):
        with FileLock(root/'workbench-save.lock'):
            before = fetch(store,identity,launcher/'lang')
            docs,values=_single_line(before,focus) if focus is not None else (before[2],before[4])
        editor = Path(tempfile.mkdtemp(prefix='MOS-Dialogue-')).resolve()
        keep = False
        audio_dir = None
        try:
            title = store.catalog_snapshot()[0][identity].get('name') or identity
            if not skills and identity in _STORY_INDEX['looks']:
                title += ' · 同一事件的修改会影响共用它的形态'
            hidden = sum(key not in before[2].get(name,{}) for name,key in before[5])
            if focus is not None:title+=' · 当前台词 '+focus[1]
            prepare(editor,launcher,docs,values,bool(before[3]),title,hidden,**({"skills":True} if skills else {}))
            if not skills and before[3] and any(before[3][2].values()):
                page = editor/PAGE
                try:
                    original = page.read_text('utf8')
                    audio_dir = Path(tempfile.mkdtemp(prefix='mos-audio-', dir=page.parent))
                    enhanced = audition_page(original, audio_dir, before)
                    if enhanced != original:
                        write(page, enhanced.encode('utf8'))
                except OSError:
                    # Optional audition must not prevent the normal text editor opening.
                    if not plain_file(page):
                        raise
            proc = spawn([str(editor/EXE),'--custom-translation-window'],cwd=str(editor),
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),task_id='faust-dialogue')
            keep = True
            try:
                code = proc.wait()
            finally:
                forget(proc)
            require(code==0,'自定义汉化异常退出，未同步 · ' + str(code))
            result = save(store,identity,before,editor,**({'focus':focus} if focus is not None else {}))
            keep = False
            return result
        except Exception as exc:
            if keep:
                raise ValueError(str(exc)+'。修改记录保留在 '+str(editor/'lang')) from exc
            raise
        finally:
            if not keep:
                shutil.rmtree(editor,ignore_errors=True)
            elif audio_dir is not None:
                shutil.rmtree(audio_dir,ignore_errors=True)
