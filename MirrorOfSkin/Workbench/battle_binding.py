"""Read-only handoff from a saved appearance copy to the battle owner.

The owner supplies the equipped copy. Never infer that choice from a workbench
preview, the most recent edit, a directory name, or a skin of the same tier.
Load between battles; on a failure discard the candidate.
"""
from typing import NamedTuple
import json
import coin_actions as a

class BattleData(NamedTuple):
    table: bytes
    pin: bytes

def _snapshot(store,uid,identity):
    root=a._table_root(store,uid)
    item=a.read_copies(store.root/a.COPIES)[1]['copies'].get(uid)
    a.check(item and item['identity']==identity and item['rules'],'战斗副本与所选外观不符')
    pointer=a._table_read(root,'current.json',1024)
    slot=json.loads(pointer)['slot']
    a.check(a._table_slot(slot),'无法确认动作表编号')
    folder=root/str(slot)
    a.check(folder.resolve()==folder,'动作表目录异常')
    report=a._table_status(store,uid,item,pointer)
    a.check(report and report.get('state')=='ready' and report['included']==len(item['rules']),
            '该副本仍有未确认的技能，保留原动作')
    return item,pointer,report,BattleData(a._table_read(folder,'actions.mst',12*1024*1024),
                                       a._table_read(folder,'actions.pin',176))

def load_equipped(store,uid,identity):
    """Return immutable protocol-75 bytes only if independent re-resolution agrees.

    No writes. The caller checks the actual host build and supplies its own
    non-reused activation epoch. On any exception leave the original route in use.
    """
    a.check(type(uid)is str and type(identity)is str and uid and identity,'没有指定战斗副本')
    with store.lock:
        first=_snapshot(store,uid,identity)
    item,_,report,committed=first
    import coin_demo as resources
    a.check(resources._lock.acquire(False),'动作资源正在使用')
    try:
        components=a._table_components(True)
        checked,blob,pin=a._compile_table(uid,item,components,lambda *address:a._inspect_clip(resources,*address,store=store),store=store)
        a.check((checked,blob,pin)==(report,committed.table,committed.pin),'动作来源或已提交的选择发生变化')
        with store.lock:
            a.check(components==a._table_components(True) and first==_snapshot(store,uid,identity),
                    '核对时战斗副本或组件已改变')
        return BattleData(blob,pin)
    finally:
        try:resources._forget()
        finally:resources._lock.release()
