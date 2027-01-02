"""Prepare fresh effect snapshot in a separate interpreter before injection."""
import json,os,pathlib,subprocess,sys,time,importlib.util

def _mos_data():
    path=pathlib.Path(__file__).resolve().parents[1]/"core"/"mos_data.py"
    spec=importlib.util.spec_from_file_location("_fx_mos_data",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

mos_data=_mos_data()

def _runtime_module():
    path=pathlib.Path(__file__).resolve().parents[1]/'core'/'launcher_runtime.py'
    spec=importlib.util.spec_from_file_location('_fx_launcher_runtime',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

runtime=_runtime_module()

def _process_manager(data):
    path=pathlib.Path(__file__).resolve().parents[1]/'core'/'python_process_manager.py'
    spec=importlib.util.spec_from_file_location('_fx_python_process_manager',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.PythonProcessManager(data)

def launcher_python(root):
    python=runtime.find_python(root)
    if not python:raise RuntimeError('找不到启动器 Python，请检查启动器安装')
    return pathlib.Path(python)

def prepare(root,game_dir,log,python_exe=None,timeout=600,cancelled=None):
    addon=pathlib.Path(root);data=mos_data.data_dir();active=mos_data.path(addon,'fx-active.bin')
    try:active.unlink(missing_ok=True)
    except OSError as exc:raise RuntimeError('无法清除旧特效快照，停止加载原生插件') from exc
    runner=addon/'Workbench/fx/fx_prepare_runner.py'
    try:
        state_file=mos_data.path(addon,'fx_active.json')
        if not state_file.is_file():log('特效方案未启用');return False
        state=json.loads(state_file.read_text(encoding='utf-8-sig'))
        if not isinstance(state,dict) or type(state.get('enabled')) is not bool or not isinstance(state.get('name'),str):raise ValueError('特效启用状态无效')
        if not state['enabled']:log('特效方案未启用');return False
        if cancelled and cancelled():raise RuntimeError('特效准备已取消')
        if runtime.is_host_mode(addon):
            workbench=addon/'Workbench'
            for folder in ('', 'fx', 'core', 'pool', 'scan', 'tools'):
                path=str(workbench/folder) if folder else str(workbench)
                if path not in sys.path:sys.path.insert(0,path)
            import fx_activation
            if cancelled and cancelled():raise RuntimeError('特效准备已取消')
            log('正在读取游戏资源并准备特效方案，首次建立索引可能需要几分钟')
            ok=fx_activation.prepare_start(data,game_dir,log)
            if cancelled and cancelled():raise RuntimeError('特效准备已取消')
            if ok and active.is_file():
                log('特效方案快照已准备');return True
            raise RuntimeError('特效方案准备失败')
        if python_exe:command=[str(python_exe),'-B',str(runner),str(data),str(game_dir)]
        else:command=runtime.command(addon,runner,str(data),str(game_dir),python_flags=('-B',))
        log('正在读取游戏资源并准备特效方案，首次建立索引可能需要几分钟')
        manager=_process_manager(data)
        env=runtime.child_env(addon,dict(os.environ,PYTHONIOENCODING='utf-8',PYTHONUTF8='1'))
        process=manager.spawn(command,cwd=str(addon),task_id='prepare-effect-snapshot',
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',errors='replace',
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),env=env)
        deadline=time.monotonic()+timeout
        try:
            while True:
                if cancelled and cancelled():raise RuntimeError('特效准备已取消')
                left=deadline-time.monotonic()
                if left<=0:raise RuntimeError('特效准备超时')
                try:stdout,stderr=process.communicate(timeout=min(.25,left));break
                except subprocess.TimeoutExpired:continue
        except BaseException:
            manager.cancel(process,reason='effect preparation interrupted or timed out')
            process.communicate();raise
        finally:
            manager.release(process)
        if cancelled and cancelled():raise RuntimeError('特效准备已取消')
        if process.returncode==0 and active.is_file():
            log('特效方案快照已准备');return True
        raise RuntimeError((stderr or stdout or ('退出码 %d'%process.returncode)).strip()[-1000:])
    except Exception as exc:
        try:active.unlink(missing_ok=True)
        except OSError as cleanup:raise RuntimeError('无法清除特效快照，停止加载原生插件') from cleanup
        log('特效未启用：'+str(exc));return False

