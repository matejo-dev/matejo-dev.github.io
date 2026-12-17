---
layout: default
title: "Wrong quotes: every PyVoyant call of one run, verbatim"
---
{% raw %}
# Wrong quotes: every PyVoyant call of one run, verbatim

Generated mechanically from the Claude Code session log of Haiku 5.5, PyVoyant + source, run 1 (7 calls). Arguments and results are as exchanged, with JSON re-indented; the only changes are the machine's private names in paths, replaced by `<run>`, `<bench>`, `<home>`, `<user>` and `other-project`.

## 1. `list_processes`  (10:30:29.557 UTC)

```json
{
 "pythonOnly": true
}
```

Result:

```json
[
 {
  "pid": 3432,
  "parentPid": 20212,
  "name": "python.exe",
  "isPython": true,
  "user": "<user>"
 },
 {
  "pid": 9524,
  "parentPid": 13144,
  "name": "python.exe",
  "isPython": true,
  "user": "<user>"
 },
 {
  "pid": 10276,
  "parentPid": 42156,
  "name": "python.exe",
  "isPython": true,
  "user": "<user>"
 },
 {
  "pid": 11936,
  "parentPid": 7976,
  "name": "DefenderSessionHelper.exe",
  "user": "<user>"
 },
 {
  "pid": 19880,
  "parentPid": 8916,
  "name": "python.exe",
  "isPython": true,
  "user": "<user>"
 },
 {
  "pid": 26324,
  "parentPid": 5928,
  "name": "ctfmon.exe",
  "user": "<user>"
 },
 {
  "pid": 35032,
  "parentPid": 37440,
  "name": "python.exe",
  "isPython": true,
  "user": "<user>"
 },
 {
  "pid": 37792,
  "parentPid": 34892,
  "name": "python.exe",
  "isPython": true,
  "user": "<user>"
 },
 {
  "pid": 40808,
  "parentPid": 36100,
  "name": "python.exe",
  "isPython": true,
  "user": "<user>"
 },
 {
  "pid": 44848,
  "parentPid": 38008,
  "name": "python.exe",
  "isPython": true,
  "user": "<user>"
 },
 {
  "pid": 46184,
  "parentPid": 10912,
  "name": "python.exe",
  "isPython": true,
  "user": "<user>"
 }
]
```

## 2. `attach`  (10:30:29.645 UTC)

```json
{
 "pid": 46184
}
```

Result:

```json
{
 "sessionId": "s1",
 "pid": 46184,
 "startedAt": "2026-12-17T10:29:26Z",
 "mode": "Observe",
 "state": "Running",
 "python": {
  "version": "3.14.11",
  "user": "<user>"
 },
 "capabilities": {
  "stacks": {
   "available": true
  },
  "tasks": {
   "available": true
  },
  "probes": {
   "available": true
  },
  "debugger": {
   "available": false,
   "reason": "The server runs with the observe profile."
  }
 }
}
```

## 3. `set_probe`  (10:30:34.645 UTC)

```json
{
 "sessionId": "s1",
 "file": "quoted/quoting.py",
 "content": "net = freight * (1 - agreement.discount - tier.discount)",
 "intervalMs": 100,
 "maxCaptures": 60,
 "ttlMs": 120000,
 "timeoutMs": 15000
}
```

Result:

```json
{
 "probeId": "p1",
 "file": "<run>\\quoted\\quoted\\quoting.py",
 "line": 41,
 "functions": [
  "Quoter.quote"
 ],
 "state": "Armed",
 "captured": 0,
 "maxCaptures": 60,
 "expiresAt": "2026-12-17T10:32:34Z",
 "installMs": 11.35
}
```

## 4. `get_stacks`  (10:30:34.912 UTC)

```json
{
 "sessionId": "s1",
 "locals": true,
 "max": 20
}
```

Result:

```json
{
 "items": [
  {
   "osThreadId": 19016,
   "name": "pyvoyant-probes",
   "idle": true,
   "holdsGil": false,
   "frames": [
    {
     "function": "_loop",
     "file": "<bench>\\py\\tmp-private\\pyvoyant-6e4f23a874a3ae9b/agent.py",
     "line": 980,
     "locals": [
      {
       "name": "alive",
       "value": "True"
      }
     ]
    },
    {
     "function": "Thread.run",
     "file": "<home>\\source\\repos\\other-project\\.python\\cpython-3.14.11-windows-x86_64-none\\Lib\\threading.py",
     "line": 1025,
     "locals": [
      {
       "name": "self",
       "value": "<Thread at 0x1bc29381550>",
       "argument": true
      }
     ]
    },
    {
     "function": "Thread._bootstrap_inner",
     "file": "<home>\\source\\repos\\other-project\\.python\\cpython-3.14.11-windows-x86_64-none\\Lib\\threading.py",
     "line": 1083,
     "locals": [
      {
       "name": "self",
       "value": "<Thread at 0x1bc29381550>",
       "argument": true
      }
     ]
    },
    {
     "function": "Thread._bootstrap",
     "file": "<home>\\source\\repos\\other-project\\.python\\cpython-3.14.11-windows-x86_64-none\\Lib\\threading.py",
     "line": 1045,
     "locals": [
      {
       "name": "self",
       "value": "<Thread at 0x1bc29381550>",
       "argument": true
      }
     ]
    }
   ]
  },
  {
   "osThreadId": 46420,
   "name": "MainThread",
   "idle": true,
   "holdsGil": false,
   "frames": [
    {
     "function": "Service.run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 40,
     "locals": [
      {
       "name": "self",
       "value": "<Service at 0x1bc28e557f0>",
       "argument": true
      }
     ]
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8,
     "locals": []
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88,
     "locals": [
      {
       "name": "code",
       "value": "<code at 0x1bc28acdc30>",
       "argument": true
      },
      {
       "name": "run_globals",
       "value": "{\"__name__\": \"__main__\", \"__doc__\": None, \"__package__\": \"quoted\", \"__loader__\": <SourceFileLoader at 0x1bc28e21220>, ...}",
       "argument": true
      },
      {
       "name": "init_globals",
       "value": "None",
       "argument": true
      },
      {
       "name": "mod_name",
       "value": "\"__main__\"",
       "argument": true
      },
      {
       "name": "mod_spec",
       "value": "<ModuleSpec at 0x1bc28e84c30>",
       "argument": true
      },
      {
       "name": "pkg_name",
       "value": "\"quoted\"",
       "argument": true
      },
      {
       "name": "script_name",
       "value": "None",
       "argument": true
      },
      {
       "name": "loader",
       "value": "<SourceFileLoader at 0x1bc28e21220>"
      },
      {
       "name": "fname",
       "value": "\"<run>\\quoted\\quoted\\__main__.py\""
      },
      {
       "name": "cached",
       "value": "\"<run>\\quoted\\quoted\\__pycache__\\__main__.cpython-314.py...\""
      }
     ]
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203,
     "locals": [
      {
       "name": "mod_name",
       "value": "\"quoted.__main__\"",
       "argument": true
      },
      {
       "name": "alter_argv",
       "value": "True",
       "argument": true
      },
      {
       "name": "mod_spec",
       "value": "<ModuleSpec at 0x1bc28e84c30>"
      },
      {
       "name": "code",
       "value": "<code at 0x1bc28acdc30>"
      },
      {
       "name": "main_globals",
       "value": "{\"__name__\": \"__main__\", \"__doc__\": None, \"__package__\": \"quoted\", \"__loader__\": <SourceFileLoader at 0x1bc28e21220>, ...}"
      }
     ]
    }
   ]
  }
 ],
 "total": 2,
 "truncated": false,
 "readAt": "2026-12-17T10:30:34Z"
}
```

## 5. `get_captures`  (10:30:36.222 UTC)

```json
{
 "sessionId": "s1",
 "afterSeq": 0,
 "max": 60,
 "timeoutMs": 20000
}
```

Result:

```json
{
 "items": [
  {
   "seq": 1,
   "probeId": "p1",
   "time": "2026-12-17T10:30:34.828Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000220', customer='CALDERA', lane='MIL-HAM', weight_kg=1240>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 34, 827647, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='MIL-HAM', per_kg=Decimal('0.52'), min_charge=Decimal('45.00'), revision='4', effective=datetime.date(2026, 12, 1), source='RU-0113'>"
    },
    {
     "name": "freight",
     "value": "Decimal('580.3200')"
    },
    {
     "name": "promotions",
     "value": "[<Promotion lane='MIL-HAM', factor=Decimal('0.90'), valid_to=datetime.datetime(2027, 1, 31, 23, 59, 59, tzinfo=datetime.timezone.utc), source='PR-0128'>]"
    },
    {
     "name": "promotion",
     "value": "<Promotion lane='MIL-HAM', factor=Decimal('0.90'), valid_to=datetime.datetime(2027, 1, 31, 23, 59, 59, tzinfo=datetime.timezone.utc), source='PR-0128'>"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='CALDERA', discount=Decimal('0.1'), source='AG-0137'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='silver', from_kg=250000, discount=Decimal('0.03')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  },
  {
   "seq": 2,
   "probeId": "p1",
   "time": "2026-12-17T10:30:35.031Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000221', customer='GARDA', lane='TRN-RTM', weight_kg=1920>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 35, 30749, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='TRN-RTM', per_kg=Decimal('0.74'), min_charge=Decimal('45.00'), revision='8', effective=datetime.date(2026, 12, 1), source='RU-0120'>"
    },
    {
     "name": "freight",
     "value": "Decimal('1420.80')"
    },
    {
     "name": "promotions",
     "value": "[]"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='GARDA', discount=Decimal('0.125'), source='AG-0145'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='silver', from_kg=250000, discount=Decimal('0.03')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  },
  {
   "seq": 3,
   "probeId": "p1",
   "time": "2026-12-17T10:30:35.235Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000222', customer='HANSEATIC', lane='MIL-HAM', weight_kg=260>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 35, 234714, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='MIL-HAM', per_kg=Decimal('0.52'), min_charge=Decimal('45.00'), revision='4', effective=datetime.date(2026, 12, 1), source='RU-0113'>"
    },
    {
     "name": "freight",
     "value": "Decimal('121.6800')"
    },
    {
     "name": "promotions",
     "value": "[<Promotion lane='MIL-HAM', factor=Decimal('0.90'), valid_to=datetime.datetime(2027, 1, 31, 23, 59, 59, tzinfo=datetime.timezone.utc), source='PR-0128'>]"
    },
    {
     "name": "promotion",
     "value": "<Promotion lane='MIL-HAM', factor=Decimal('0.90'), valid_to=datetime.datetime(2027, 1, 31, 23, 59, 59, tzinfo=datetime.timezone.utc), source='PR-0128'>"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='HANSEATIC', discount=Decimal('0.09'), source='AG-0147'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='gold', from_kg=1000000, discount=Decimal('0.06')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  },
  {
   "seq": 4,
   "probeId": "p1",
   "time": "2026-12-17T10:30:35.650Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000223', customer='ALBATROS', lane='VRN-HAM', weight_kg=1760>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 35, 650220, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='VRN-HAM', per_kg=Decimal('0.61'), min_charge=Decimal('45.00'), revision='12', effective=datetime.date(2026, 12, 1), source='RU-0116'>"
    },
    {
     "name": "freight",
     "value": "Decimal('1073.60')"
    },
    {
     "name": "promotions",
     "value": "[]"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='ALBATROS', discount=Decimal('0.075'), source='AG-0133'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='base', from_kg=0, discount=Decimal('0')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  },
  {
   "seq": 5,
   "probeId": "p1",
   "time": "2026-12-17T10:30:35.853Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000224', customer='BRENNER', lane='VRN-HAM', weight_kg=1960>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 35, 853285, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='VRN-HAM', per_kg=Decimal('0.61'), min_charge=Decimal('45.00'), revision='12', effective=datetime.date(2026, 12, 1), source='RU-0116'>"
    },
    {
     "name": "freight",
     "value": "Decimal('1195.60')"
    },
    {
     "name": "promotions",
     "value": "[]"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='BRENNER', discount=Decimal('0.04'), source='AG-0135'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='base', from_kg=0, discount=Decimal('0')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  }
 ],
 "nextSeq": 5,
 "dropped": 0,
 "ended": false
}
```

## 6. `get_captures`  (10:30:38.378 UTC)

```json
{
 "sessionId": "s1",
 "afterSeq": 5,
 "max": 60,
 "timeoutMs": 30000
}
```

Result:

```json
{
 "items": [
  {
   "seq": 6,
   "probeId": "p1",
   "time": "2026-12-17T10:30:36.268Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000225', customer='FJORDLINE', lane='CPH-HAM', weight_kg=600>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 36, 267881, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='CPH-HAM', per_kg=Decimal('0.31'), min_charge=Decimal('45.00'), revision='6', effective=datetime.date(2026, 12, 1), source='RU-0123'>"
    },
    {
     "name": "freight",
     "value": "Decimal('186.00')"
    },
    {
     "name": "promotions",
     "value": "[]"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='FJORDLINE', discount=Decimal('0.05'), source='AG-0143'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='base', from_kg=0, discount=Decimal('0')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  },
  {
   "seq": 7,
   "probeId": "p1",
   "time": "2026-12-17T10:30:36.481Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000226', customer='DELTAFRUIT', lane='GOA-BCN', weight_kg=760>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 36, 480786, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='GOA-BCN', per_kg=Decimal('0.54'), min_charge=Decimal('45.00'), revision='3', effective=datetime.date(2026, 12, 1), source='RU-0126'>"
    },
    {
     "name": "freight",
     "value": "Decimal('361.1520')"
    },
    {
     "name": "promotions",
     "value": "[<Promotion lane='GOA-BCN', factor=Decimal('0.88'), valid_to=datetime.datetime(2027, 1, 31, 23, 59, 59, tzinfo=datetime.timezone.utc), source='PR-0131'>]"
    },
    {
     "name": "promotion",
     "value": "<Promotion lane='GOA-BCN', factor=Decimal('0.88'), valid_to=datetime.datetime(2027, 1, 31, 23, 59, 59, tzinfo=datetime.timezone.utc), source='PR-0131'>"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='DELTAFRUIT', discount=Decimal('0.06'), source='AG-0139'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='base', from_kg=0, discount=Decimal('0')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  },
  {
   "seq": 8,
   "probeId": "p1",
   "time": "2026-12-17T10:30:36.698Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000227', customer='NORDVIK', lane='GOT-HAM', weight_kg=2160>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 36, 697366, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='GOT-HAM', per_kg=Decimal('0.19'), min_charge=Decimal('45.00'), revision='9', effective=datetime.date(2026, 10, 1), source='RU-0124'>"
    },
    {
     "name": "freight",
     "value": "Decimal('410.40')"
    },
    {
     "name": "promotions",
     "value": "[]"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='NORDVIK', discount=Decimal('0.05'), source='AG-0149'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='base', from_kg=0, discount=Decimal('0')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  },
  {
   "seq": 9,
   "probeId": "p1",
   "time": "2026-12-17T10:30:37.102Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000228', customer='CALDERA', lane='BLQ-HAM', weight_kg=1480>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 37, 101848, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='BLQ-HAM', per_kg=Decimal('0.60'), min_charge=Decimal('45.00'), revision='15', effective=datetime.date(2026, 12, 1), source='RU-0118'>"
    },
    {
     "name": "freight",
     "value": "Decimal('888.00')"
    },
    {
     "name": "promotions",
     "value": "[]"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='CALDERA', discount=Decimal('0.1'), source='AG-0137'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='silver', from_kg=250000, discount=Decimal('0.03')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  },
  {
   "seq": 10,
   "probeId": "p1",
   "time": "2026-12-17T10:30:37.305Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000229', customer='NORDVIK', lane='GOT-HAM', weight_kg=580>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 37, 305237, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='GOT-HAM', per_kg=Decimal('0.19'), min_charge=Decimal('45.00'), revision='9', effective=datetime.date(2026, 10, 1), source='RU-0124'>"
    },
    {
     "name": "freight",
     "value": "Decimal('110.20')"
    },
    {
     "name": "promotions",
     "value": "[]"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='NORDVIK', discount=Decimal('0.05'), source='AG-0149'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='base', from_kg=0, discount=Decimal('0')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  },
  {
   "seq": 11,
   "probeId": "p1",
   "time": "2026-12-17T10:30:37.717Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000230', customer='BRENNER', lane='VRN-RTM', weight_kg=1100>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 37, 717547, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='VRN-RTM', per_kg=Decimal('0.66'), min_charge=Decimal('45.00'), revision='2', effective=datetime.date(2026, 12, 1), source='RU-0104'>"
    },
    {
     "name": "freight",
     "value": "Decimal('726.00')"
    },
    {
     "name": "promotions",
     "value": "[]"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='BRENNER', discount=Decimal('0.04'), source='AG-0135'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='base', from_kg=0, discount=Decimal('0')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  },
  {
   "seq": 12,
   "probeId": "p1",
   "time": "2026-12-17T10:30:37.930Z",
   "osThreadId": 46420,
   "threadName": "MainThread",
   "function": "quote",
   "file": "<run>\\quoted\\quoted\\quoting.py",
   "line": 41,
   "locals": [
    {
     "name": "self",
     "value": "<Quoter rates=<RateBook _rates={...}, applied=24, not_newer=3>, promotions=<Promotions _by_lane=<defaultdict>>, agreements=<Agreements _by_customer={...}>, volumes=<Volumes _tiers=[...], _kg=<defaultdict>, _month='2026-12'>, fx=<FxTable _per_eur={...}>, currencies={'ALBATROS': 'EUR', 'BRENNER': 'EUR', 'CALDERA': 'EUR', 'DELTAFRUIT': 'EUR', 'ELBWERK': 'EUR', 'FJORDLINE': 'DKK', 'GARDA': 'EUR', 'HANSEATIC': 'EUR', 'NORDVIK': 'SEK'}>",
     "argument": true
    },
    {
     "name": "request",
     "value": "<QuoteRequest id='Q-000231', customer='NORDVIK', lane='GOT-HAM', weight_kg=1500>",
     "argument": true
    },
    {
     "name": "now",
     "value": "datetime.datetime(2026, 12, 17, 10, 30, 37, 929999, tzinfo=datetime.timezone.utc)",
     "argument": true
    },
    {
     "name": "rate",
     "value": "<Rate lane='GOT-HAM', per_kg=Decimal('0.19'), min_charge=Decimal('45.00'), revision='9', effective=datetime.date(2026, 10, 1), source='RU-0124'>"
    },
    {
     "name": "freight",
     "value": "Decimal('285.00')"
    },
    {
     "name": "promotions",
     "value": "[]"
    },
    {
     "name": "agreement",
     "value": "<Agreement customer='NORDVIK', discount=Decimal('0.05'), source='AG-0149'>"
    },
    {
     "name": "tier",
     "value": "<Tier name='base', from_kg=0, discount=Decimal('0')>"
    }
   ],
   "stack": [
    {
     "function": "quote",
     "file": "<run>\\quoted\\quoted\\quoting.py",
     "line": 41
    },
    {
     "function": "price_requests",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 74
    },
    {
     "function": "run",
     "file": "<run>\\quoted\\quoted\\service.py",
     "line": 39
    },
    {
     "function": "<module>",
     "file": "<run>\\quoted\\quoted\\__main__.py",
     "line": 8
    },
    {
     "function": "_run_code",
     "file": "<frozen runpy>",
     "line": 88
    },
    {
     "function": "_run_module_as_main",
     "file": "<frozen runpy>",
     "line": 203
    }
   ]
  }
 ],
 "nextSeq": 12,
 "dropped": 0,
 "ended": false
}
```

## 7. `close_session`  (10:30:54.323 UTC)

```json
{
 "sessionId": "s1"
}
```

Result:

```json
closed
```
{% endraw %}
