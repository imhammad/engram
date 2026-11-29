"""Give tqdm a thread lock instead of a multiprocessing one.

The model libraries show tqdm progress bars while loading ("Loading
weights"). The first bar makes tqdm create a multiprocessing RLock, a POSIX
semaphore that is never released. At every quit Python's resource tracker
then warned "There appear to be 1 leaked semaphore objects". The engine
draws its bars from threads, never from other processes, so a thread lock is
enough. Import this before any model is loaded.
"""

import threading

try:
    import tqdm
except ImportError:  # the test environment has no model libraries, so no tqdm
    tqdm = None

if tqdm is not None:
    tqdm.tqdm.set_lock(threading.RLock())
