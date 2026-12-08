"""Windows process-tree ownership shared by model and browser workers."""
import os
import subprocess
import time
from exceptions import IntegrationError


def create_job(process):
    """Own Windows descendants even when the CLI leader exits first."""
    if os.name != 'nt':
        return None
    import ctypes as c
    from ctypes import wintypes as w

    class Basic(c.Structure):
        _fields_ = [('times', c.c_longlong * 2), ('flags', w.DWORD),
                    ('minimum', c.c_size_t), ('maximum', c.c_size_t), ('processes', w.DWORD),
                    ('affinity', c.c_size_t), ('priority', w.DWORD), ('scheduling', w.DWORD)]

    class Limits(c.Structure):
        _fields_ = [('basic', Basic), ('io', c.c_ulonglong * 6), ('memory', c.c_size_t * 4)]

    kernel = c.WinDLL('kernel32', use_last_error=True)
    kernel.CreateJobObjectW.argtypes, kernel.CreateJobObjectW.restype = [c.c_void_p, w.LPCWSTR], w.HANDLE
    kernel.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    kernel.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    handle = kernel.CreateJobObjectW(None, None)
    if not handle:
        raise c.WinError(c.get_last_error())
    try:
        limits = Limits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if (not kernel.SetInformationJobObject(handle, 9, c.byref(limits), c.sizeof(limits))
                or not kernel.AssignProcessToJobObject(handle, int(process._handle))):
            raise c.WinError(c.get_last_error())
        return kernel, handle
    except BaseException:
        kernel.CloseHandle(handle)
        raise

def resume_process(process, kernel):
    """Resume the primary thread after assigning the suspended process."""
    import ctypes as c
    from ctypes import wintypes as w

    class Thread(c.Structure):
        _fields_ = [('size', w.DWORD), ('usage', w.DWORD), ('id', w.DWORD),
                    ('owner', w.DWORD), ('priority', w.LONG), ('delta', w.LONG), ('flags', w.DWORD)]

    kernel.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
    kernel.CreateToolhelp32Snapshot.restype = w.HANDLE
    kernel.Thread32First.argtypes = kernel.Thread32Next.argtypes = [w.HANDLE, c.POINTER(Thread)]
    kernel.OpenThread.argtypes, kernel.OpenThread.restype = [w.DWORD, w.BOOL, w.DWORD], w.HANDLE
    kernel.ResumeThread.argtypes, kernel.ResumeThread.restype = [w.HANDLE], w.DWORD
    snapshot = kernel.CreateToolhelp32Snapshot(0x4, 0)  # TH32CS_SNAPTHREAD
    if snapshot == w.HANDLE(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        entry = Thread()
        entry.size = c.sizeof(entry)
        found = kernel.Thread32First(snapshot, c.byref(entry))
        while found:
            if entry.owner == process.pid:
                thread = kernel.OpenThread(0x2, False, entry.id)  # THREAD_SUSPEND_RESUME
                if not thread:
                    raise c.WinError(c.get_last_error())
                try:
                    if kernel.ResumeThread(thread) == 0xFFFFFFFF:
                        raise c.WinError(c.get_last_error())
                    return
                finally:
                    kernel.CloseHandle(thread)
            found = kernel.Thread32Next(snapshot, c.byref(entry))
        raise OSError('Primary thread not found')
    finally:
        kernel.CloseHandle(snapshot)


class BrowserProcessTree:
    """Keep the session's Windows descendants owned after individual CLIs exit."""
    def __init__(self):
        self.job = None

    def active_count(self):
        if self.job is None:
            return 0
        import ctypes as c
        from ctypes import wintypes as w

        class Accounting(c.Structure):
            _fields_ = [('times', c.c_longlong * 4), ('faults', w.DWORD),
                        ('total', w.DWORD), ('active', w.DWORD), ('terminated', w.DWORD)]

        kernel, handle = self.job
        kernel.QueryInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.c_void_p]
        info = Accounting()
        if not kernel.QueryInformationJobObject(handle, 1, c.byref(info), c.sizeof(info), None):
            raise c.WinError(c.get_last_error())
        return info.active

    def _release_empty(self):
        if self.job is not None and self.active_count() == 0:
            kernel, handle = self.job
            kernel.CloseHandle(handle)
            self.job = None

    def run(self, args, **kwargs):
        if os.name != 'nt':
            return subprocess.run(args, **kwargs)
        timeout, data = kwargs.pop('timeout'), kwargs.pop('input', None)
        process = subprocess.Popen(args, stdin=subprocess.PIPE, **kwargs,
                                   creationflags=subprocess.CREATE_NO_WINDOW | 0x4)
        try:
            if self.job is None:
                self.job = create_job(process)
            elif not self.job[0].AssignProcessToJobObject(self.job[1], int(process._handle)):
                raise OSError('Cannot assign browser CLI to the owned job')
            resume_process(process, self.job[0])
            process.communicate(input=data, timeout=timeout)
            return subprocess.CompletedProcess(args, process.returncode)
        finally:
            try:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
            finally:
                try:
                    if process.stdin is not None:
                        process.stdin.close()
                finally:
                    self._release_empty()

    def stop(self):
        """Return False where forced ownership is unsupported; never guess PIDs."""
        if os.name != 'nt':
            return False
        if self.job is None:
            return False
        kernel, handle = self.job
        if not kernel.TerminateJobObject(handle, 1):
            raise IntegrationError('agent-browser', 'BROWSER_STOP_NOT_CONFIRMED')
        deadline = time.monotonic() + 5
        while self.active_count():
            if time.monotonic() >= deadline:
                raise IntegrationError('agent-browser', 'BROWSER_STOP_NOT_CONFIRMED')
            time.sleep(.05)
        self._release_empty()
        return True

