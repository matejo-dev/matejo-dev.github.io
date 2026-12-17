---
layout: post
title: "sys.remote_exec from a sidecar: what CPython 3.14's debugger hook needs in a container"
description: "What PEP 768's sys.remote_exec needed to work from a Kubernetes sidecar, what it cannot do on a blocked main thread, and what line probes built on it cost, from building PyVoyant."
---
CPython 3.14 shipped [PEP 768](https://peps.python.org/pep-0768/): `sys.remote_exec(pid, script)`
asks a running interpreter to execute a Python file at its next safe point. You don't restart the
target and you don't use gdb. It's the hook debuggers have wanted for years. I used it to build line
probes for [PyVoyant](https://github.com/matejo-dev/PyVoyant), an MCP server I wrote that lets an AI
coding agent diagnose a running Python process. A probe captures a line's locals in a live process
without suspending any of its threads.

Between two processes of one user that see the same files, on a machine that doesn't restrict
tracing, `sys.remote_exec` needs nothing more. From a sidecar container next to the target, which is
where you'd want a diagnostic tool on Kubernetes, the files differ and usually the user does too.
This post covers what it took to make it work there in the setups I ran, and what it can't do at all.
Numbers come from PyVoyant's test suite or are marked as single measurements, with the setup they
were taken in. Where I describe a fix, it is PyVoyant's way through, not the only one.

## 1. The caller must see the target's files, not just its PID

Sharing the PID namespace with the target isn't enough. Both `sys.remote_exec` and the 3.14 asyncio
task reader (`python -m asyncio ps`'s machinery) work from the target's memory map. They find the
target's interpreter **by the file paths in that map**, and they open those paths in the *caller's*
filesystem. In a sidecar those paths point into another container's image, so they don't exist or
they are different files.

The script path is checked twice, in two places. The caller checks that it can read the file before
it schedules anything (a missing file is a `FileNotFoundError` in the caller). The target opens the
same path later, when it runs it. So one path has to name the same file in both, and the file has to
stay there, unchanged, until the target has run it: `sys.remote_exec` returns when the request is
scheduled, and nothing tells the caller that the script ran.

A single measurement, in Docker on x86-64 (the server on CPython 3.14.10 in its own container, the
target in another container sharing the PID namespace): with the caller outside the target's
filesystem view, reading a 3.14.0 target's tasks failed, and `sys.remote_exec` refused a script path
that the caller could not see. Once the caller entered `/proc/<pid>/root`, the target's root as the
target sees it, both worked for a 3.14.10 and a 3.14.0 target.

So in PyVoyant the code that injects runs *inside the target's filesystem view*, with an interpreter
of the **target's major and minor version**. (CPython asks more than that in two cases I did not
run: a pre-release must match exactly, and a free-threaded build is a different build.) A sidecar
whose image has the same interpreter files at the same paths, and shares a directory for the script,
may not need to change root at all; I did not try that.

What the change of root took, for a target running as another user:

- a server running as root, in the target's user namespace;
- `CAP_SYS_CHROOT`, for the `chroot` itself;
- `CAP_SYS_PTRACE`, because the kernel checks access to `/proc/<pid>/root` the way it checks access
  to the process's memory: a root server without it got `Permission denied`. Docker does not grant
  this one by default;
- `CAP_SETUID` and `CAP_SETGID` to take the target's user and groups, and `CAP_SETPCAP` to give up
  every other capability before doing so.

Probes need more than injection. The request and the captures travel through a directory in the
target's `/tmp`, which must be writable; handing that directory to a target of another user takes
`CAP_CHOWN`, `CAP_FOWNER` and `CAP_DAC_OVERRIDE`. With only the five capabilities above, stacks and
tasks worked and probes were reported unavailable (tested in the project's Kubernetes job). In a
pod, add `shareProcessNamespace: true`, and note that `SYS_PTRACE` is outside the *Baseline* Pod
Security Standard: the namespace has to admit the pod.

## 2. Ubuntu's default `ptrace_scope` refuses a same-user peer

My first design kept privileges low. It ran the *target's own* interpreter, as the target's user,
with no capability the target lacks. The task and probe tests passed on my machine and failed for
every target in CI, on GitHub's hosted Ubuntu runners.

The cause is the kernel's Yama module. With `kernel.yama.ptrace_scope` at 1, Ubuntu's default, a
process may attach to another process of the same user, or read its memory, only if it is that
process's ancestor, or the target has named it as its tracer (`PR_SET_PTRACER`), or it holds
`CAP_SYS_PTRACE`. A sidecar is never the target's ancestor. With the setting at 0, the same tests
passed. This applies outside containers too: two unrelated processes of one user on an Ubuntu laptop
are in the same position.

PyVoyant's fix is to run the reader and the injection in the **server's own interpreter**, when it
is the target's major.minor version and the server holds the five capabilities listed above. A
child process of the server enters the target's filesystem view, takes the target's user, and keeps
exactly one capability, `CAP_SYS_PTRACE`. (The server's container still needs the whole set; it is
that child that keeps one.) When those conditions aren't met it falls back to the target's
interpreter, which Yama then refuses. Giving `CAP_SYS_PTRACE` to the target's own interpreter was
rejected: that program comes from the target's image, which the server has no reason to trust, and
it would hold a capability that can trace the server. One run of the target's interpreter remains:
only it can say whether it was built with remote debugging, and that check reads no memory. This
decision is
[ADR-0006](https://github.com/matejo-dev/PyVoyant/blob/main/docs/adr/0006-own-interpreter-acts-on-a-target-of-its-version.md),
with the alternatives that were considered.

The consequence worth knowing is that **where Yama's mode 1 applies, PyVoyant's Python version stops
being independent of the target's.** The sidecar has to run CPython 3.14 to inject into a 3.14
target. Mode 2 was not tested, and in mode 3 nothing may attach, with or without the capability.

## 3. The script runs on the main thread, when that thread reaches a safe point

`sys.remote_exec` suspends nothing. It sets a flag in the target, and the target's **main thread**
runs the script the next time it checks that flag, which the interpreter does while executing Python
code, at function calls and loop iterations among other points. In practice:

- Under uvicorn it ran by itself, with or without traffic. An idle asyncio server with no timers ran
  it only at its next event (measured once, CPython 3.14.10).
- While the main thread is blocked in a long C call, or asleep, it doesn't run until that call
  returns. PyVoyant reports such a probe as `Pending` once its wait has passed; the probe installs
  later if the thread comes back, or expires without ever having been installed.
- **A main thread that never runs Python again is exactly the case it can't help with.** That is not
  every hang: a service whose workers are deadlocked while the main thread still turns can be
  injected. For the rest you need reads from outside the process. PyVoyant uses py-spy for thread
  stacks and the 3.14 reader for asyncio tasks, and those need no cooperation from the target. The
  task reader has a limit of its own: it sees the event loop of the main thread only, so a loop
  stuck on another thread shows no tasks.

One effect is stated in PyVoyant's contract as not verified: scheduling rewrites a word of the
interpreter's state that signal delivery also uses, so from CPython's source a signal arriving at
that exact moment could be handled late. I have not observed it.

## 4. What the outside reads show on a hang

Here is what those two reads gave an agent on a small demo app. Six asyncio workers take events from
a queue, and `main` waits on `queue.join()`. The app stops after printing "queued 6000", with no error.
The agent used PyVoyant 0.1.1 on Windows, with a CPython 3.14.11 target of its own user. It had
read the source first, so the reads below confirmed a suspicion rather than found the bug. They show
what you can see from outside a process that is not going to run your code. Results are trimmed and
paths shortened.

`list_tasks`, after the last "queued" line:

```
{"name": "Task-1", "coroutineStack": [
   {"function": "Event.wait", "file": "...\\asyncio\\locks.py", "line": 213},
   {"function": "Queue.join", "file": "...\\asyncio\\queues.py", "line": 250},
   {"function": "main", "file": "...\\ingest.py", "line": 40}]}
{"name": "Task-5", "coroutineStack": [
   {"function": "Queue.get", "file": "...\\asyncio\\queues.py", "line": 186},
   {"function": "worker", "file": "...\\ingest.py", "line": 19}]}
... Task-6 and Task-7: the same as Task-5
"total": 4
```

Four tasks where there should be seven: `main` and three of the six workers. The three live workers
wait for an empty queue, and `main` still waits for it to be done. `get_stacks` with locals then
shows what the loop was waiting for at that moment:

```
{"function": "IocpProactor._poll", "locals": [{"name": "timeout", "value": "None"},
                                              {"name": "ms", "value": "4294967295"}]}
{"function": "BaseEventLoop._run_once", "locals": [{"name": "sched_count", "value": "0"}]}
```

The only thread is idle in a wait with no time limit, with no timer and no ready callback. On their
own these reads say "waiting indefinitely, as of now": a healthy idle server looks the same. That it
is a permanent hang follows from the reads together with the source: the queue's unfinished count
can only go down through `task_done()`, and the tasks that would call it are gone.

What the reads cannot show is just as instructive. The three missing workers had ended with an
exception (a unit missing from a lookup table, so `task_done()` was never called), but these tools
list unfinished tasks, and a finished task's exception is not among what they return. Locals of a
suspended coroutine aren't on any thread's stack either. A probe on the lookup line could have
caught the failing event, but only if set before the hang, and only if that event fell on a capture:
a probe samples the locals just before the line runs, at most once per interval and up to a count.
Its loader needs the main thread to run Python, and this one never will again. On that machine,
probes were refused outright anyway. The temporary folder was reachable by another group of users,
and PyVoyant won't put captures where another account could read them.

## 5. A second pending script replaces the first

If you call `sys.remote_exec` twice before the target reaches a safe point, the second script
replaces the first. PyVoyant's integration tests pin this behaviour on CPython. Two independent
tools injecting into one process can silently drop each other's work, so injections have to be
serialized per process, and a lock around the call is not enough: the call returns before the script
has run, so the first request has to be tracked until it has. PyVoyant does that for its own
requests; two servers on one target is simply unsupported.

## 6. Probes with `sys.monitoring`: switch off after each capture

Three threads are involved. The injected loader installs the probe on the main thread, using
`sys.monitoring` (PEP 669) to watch the probed line. The capture itself is taken by whichever thread
executes that line. A thread the loader starts, the agent thread, does the rest: re-arming, writing
captures out, removal.

The naive design keeps the LINE event on and rate-limits inside the callback. That doesn't bound the
cost: the callback still runs on every execution of a hot line. What works is to return `DISABLE`
after each capture and re-arm from the agent thread once the interval has passed. Re-arming applies
to the whole function, not to one line, so each of its lines costs one callback before switching
itself off again; and the interval is the shortest gap between captures, not a rate.

Measured with
[scripts/probe_overhead.py](https://github.com/matejo-dev/PyVoyant/blob/main/scripts/probe_overhead.py)
(CPython 3.14.10, Docker Desktop on x86-64, one run each):

- On a line inside a loop that ran 25–27 million times in 2 s, the probe was called 16–18 times at a
  100 ms interval and twice at a 1000 ms one. The loop's throughput stayed within the noise (medians
  of −0.6% and +1.2% for the two intervals, with windows varying by about 3%).
- Re-arming a function and calling it once cost about 2 µs more than calling it plain for a 10-line
  function, and 155 µs for a 1000-line one. This is a synthetic measure with a callback that does
  nothing: it includes the two calls that switch the events off and on, which in PyVoyant the agent
  thread makes, not the application.
- Building one capture (an object, a dict and a list in the frame) took a median of 24–27 µs, on the
  thread that runs the line. That is the construction alone, without the callback around it and
  without writing the capture out.
- Installing is the one step that occupies the main thread for longer: it looks for the probed code
  among the objects the garbage collector tracks. It took 2–3 ms among 11,000 objects, 46–55 ms
  among one million and 124–148 ms among three million. On an asyncio server that is a latency spike,
  once per probe.

A capture never runs the application's own code to show a value: no `__repr__` of yours, no property
getter, no overridden container method. It uses the built-in implementations of exact built-in types
and shows any other object as its type and stored attributes. Since 0.3.0 that also covers `Decimal`,
dates, times and durations, and what `defaultdict`, `Counter`, named tuples and `deque` hold.
Two caveats the contract states: showing a `Decimal` creates the thread's decimal context if the
thread had none yet, as its first decimal operation would; and code the target registered
process-wide (an audit hook, a finalizer) can still run while a capture is taken, on the probed
thread. Names that look like secrets are replaced, which is best-effort and by name only.

Removal doesn't need the main thread. Switching events off, unregistering the callback and freeing the
tool id all work from the agent thread on 3.14, so a probe was removed while the main thread slept in
a long call. The agent thread does need the GIL: if another thread holds it, removal is reported as
still in progress after two seconds.

## 7. Off switches you should know about

A target can refuse `sys.remote_exec` with `-X disable-remote-debug`, `PYTHON_DISABLE_REMOTE_DEBUG`,
or a build without remote debugging. That refuses the injection only. It doesn't stop anyone allowed
to read the process's memory from reading it: on a build without remote debugging, measured once,
the asyncio tasks were still readable from outside.

PyVoyant looks for the first two before trying, in the target's command line and, on Linux, its
environment, and reports them at attach. That is a best-effort reading of text, which can miss a
switch or see one that the interpreter ignored (under `-I`, for instance). On Windows it doesn't read
another process's environment, so a target with the variable set is found out when the probe fails. A
build without remote debugging is asked of the target's own interpreter, run with nothing to inject.
Some things show up only on the probe itself: an audit hook that refuses injected scripts, a main
thread that never runs Python again, a policy that lets the caller read the target's memory but not
write it, or no free `sys.monitoring` tool id.

If you run production Python, that's worth a minute. Whoever may trace your process could already
run code in it with gdb; with `sys.remote_exec`, where neither side has it switched off, it takes
one call. And a diagnostic sidecar is itself something to guard: PyVoyant's server has no
authentication of its own, so whoever may `kubectl exec` into the sidecar may use it with its
capabilities, and captures left behind by a server that died stay in the target's `/tmp` until that
filesystem is cleaned.

## Try it

```sh
pip install pyvoyant
```

PyVoyant is alpha: released and usable, but young, and its tool contract can still change before 1.0.
The `observe` profile never suspends the target's threads. It offers thread stacks (py-spy 0.4 does
the reading; targets were read on CPython 3.9, 3.12 and 3.14), asyncio tasks and line probes (3.14).
An opt-in `debug` profile adds a debugpy debugger (`pip install "pyvoyant[debug]"`); it works on a
process in the server's own container, not from a sidecar. It was run on Linux x86-64 with glibc
and, for processes of your own user, on Windows; musl, free-threaded builds and subinterpreters are
unsupported until measured. `examples/kubernetes` has the sidecar recipe for the observe profile.
[The tool contract as of 0.3.0](https://github.com/matejo-dev/PyVoyant/blob/v0.3.0/docs/tool-contract.md)
names the test or measurement behind each behaviour of PyVoyant described above, and marks what is
inferred or still to verify; the sidecar measurement and the CI failure of sections 1 and 2 are in
ADR-0006.

For probes at work on a service that isn't stuck but answers wrongly, there is a small measured
comparison in
[An agent can guess why your Python service is wrong. Can it check?]({% post_url 2026-12-17-an-agent-can-guess-why-your-python-service-is-wrong-can-it-check %})
