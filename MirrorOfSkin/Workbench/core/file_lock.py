import os,threading,time
class LockCancelled(Exception):
 pass
class FileLock:
 """Reentrant thread lock plus one-byte OS lock shared by workbench processes."""
 def __init__(self,path,timeout=15,*,cancel=None):self.path=path;self.timeout=timeout;self.cancel=cancel;self.thread=threading.RLock();self.local=threading.local()
 def _check(self):
  if self.cancel is not None and self.cancel.is_set():raise LockCancelled()
 def __enter__(self):
  self._check()
  if self.cancel is None:self.thread.acquire()
  else:
   while not self.thread.acquire(timeout=.025):self._check()
  depth=getattr(self.local,'depth',0)
  if depth:self.local.depth=depth+1;return self
  stream=None
  try:
   self._check()
   stream=open(self.path,'a+b')
   # Windows byte-range locks can extend beyond EOF. Writing a seed byte
   # before acquiring the lock races another process already holding it.
   deadline=time.monotonic()+self.timeout
   while True:
    self._check()
    try:
     stream.seek(0)
     if os.name=='nt':
      import msvcrt
      msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
     else:
      import fcntl
      fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
     break
    except (OSError,BlockingIOError):
     if time.monotonic()>=deadline:raise TimeoutError('其他工作台正在保存，请稍后重试')
     if self.cancel is None:time.sleep(.025)
     elif self.cancel.wait(.025):raise LockCancelled()
   self.local.stream=stream;self.local.depth=1;return self
  except BaseException:
   if stream:stream.close()
   self.thread.release();raise
 def __exit__(self,*args):
  try:
   self.local.depth-=1
   if not self.local.depth:
    stream=self.local.stream
    try:
     stream.seek(0)
     if os.name=='nt':
      import msvcrt
      msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
     else:
      import fcntl
      fcntl.flock(stream.fileno(),fcntl.LOCK_UN)
    finally:stream.close();self.local.stream=None
  finally:self.thread.release()
