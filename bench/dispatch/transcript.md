---
layout: default
title: "Dispatch hang: every ClrVoyant call, verbatim"
---
{% raw %}
# Dispatch hang: every ClrVoyant call, verbatim

Generated mechanically from the Claude Code session log (87 calls, model `claude-opus-5-5`). Arguments and results are exactly as exchanged; the only change is the Windows user name in paths, replaced by `<user>`.

## 1. `debug_attach`  (16:10:34 UTC)

```json
{"pid": 24400}
```

```json
{"sessionId":"s1","pid":24400,"state":"Running"}
```

## 2. `debug_status`  (16:10:35 UTC)

```json
{}
```

```json
{"sessionId":"s1","pid":24400,"state":"Running","cpuTimeMs":437,"readAt":"2026-12-15T16:10:35.9813258+00:00"}
```

## 3. `debug_status`  (16:10:36 UTC)

```json
{}
```

```json
{"sessionId":"s1","pid":24400,"state":"Running","cpuTimeMs":437,"readAt":"2026-12-15T16:10:36.0760396+00:00"}
```

## 4. `pause`  (16:10:37 UTC)

```json
{}
```

```json
pausing
```

## 5. `get_threads`  (16:10:37 UTC)

```json
{}
```

```json
[{"id":1124,"name":".NET TP Worker"},{"id":14120,"name":".NET TP Worker"},{"id":15404,"name":".NET TP Worker"},{"id":17668,"name":".NET TP Gate"},{"id":20028,"name":"\u003CNo name\u003E"},{"id":24196,"name":".NET Timer"},{"id":26108,"name":"\u003CNo name\u003E"},{"id":27120,"name":"\u003CNo name\u003E"},{"id":30836,"name":".NET TP Worker"},{"id":41392,"name":".NET TP Worker"},{"id":41580,"name":".NET TP Worker"}]
```

## 6. `get_callstack`  (16:10:38 UTC)

```json
{"threadId": 20028}
```

```json
[]
```

## 7. `get_callstack`  (16:10:38 UTC)

```json
{"threadId": 26108}
```

```json
[]
```

## 8. `get_callstack`  (16:10:38 UTC)

```json
{"threadId": 27120}
```

```json
[{"id":1,"function":"System.Threading.Monitor.Wait()"},{"id":2,"function":"System.Threading.ManualResetEventSlim.Wait()"},{"id":3,"function":"System.Threading.Tasks.Task.SpinThenBlockingWait()"},{"id":4,"function":"System.Threading.Tasks.Task.InternalWait()"},{"id":5,"function":"System.Runtime.CompilerServices.TaskAwaiter.HandleNonSuccessAndDebuggerNotification()"},{"id":6,"function":"Program.\u003CMain\u003E()"}]
```

## 9. `get_callstack`  (16:10:39 UTC)

```json
{"threadId": 1124}
```

```json
[{"id":7,"function":"Interop.Kernel32.GetQueuedCompletionStatus()"},{"id":8,"function":"System.Threading.LowLevelLifoSemaphore.WaitForSignal()"},{"id":9,"function":"System.Threading.PortableThreadPool.WorkerThread.WorkerThreadStart()"}]
```

## 10. `get_async_graph`  (16:10:40 UTC)

```json
{"status": "WaitingForActivation"}
```

```json
{"items":[{"address":"0x2764d9630d8","status":"WaitingForActivation","asyncMethod":"RunAsync","asyncType":"Dispatch.Stock.ReplenishmentFeed","typeName":"System.Runtime.CompilerServices.AsyncTaskMethodBuilder\u003CSystem.Threading.Tasks.VoidTaskResult\u003E\u002BAsyncStateMachineBox\u003CDispatch.Stock.ReplenishmentFeed\u002B\u003CRunAsync\u003Ed__4\u003E","awaiting":["0x2764d999588"],"stopId":1,"noContinuationReason":"none","variablesReference":10},{"address":"0x2764d967198","status":"WaitingForActivation","asyncMethod":"ReadAllAsync","asyncType":"System.Threading.Channels.ChannelReader\u003CDispatch.Model.ShipmentRequest\u003E","typeName":"System.Runtime.CompilerServices.AsyncTaskMethodBuilder\u003CSystem.Threading.Tasks.VoidTaskResult\u003E\u002BAsyncStateMachineBox\u003CSystem.Threading.Channels.ChannelReader\u003CDispatch.Model.ShipmentRequest\u003E\u002B\u003CReadAllAsync\u003Ed__12\u003E","awaiting":[],"stopId":1,"awaitingEmptyReason":"notSuspended","noContinuationReason":"none","variablesReference":11},{"address":"0x2764d9671e8","status":"WaitingForActivation","asyncMethod":"WorkAsync","asyncType":"Dispatch.Dispatching.Dispatcher","typeName":"System.Runtime.CompilerServices.AsyncTaskMethodBuilder\u003CSystem.Threading.Tasks.VoidTaskResult\u003E\u002BAsyncStateMachineBox\u003CDispatch.Dispatching.Dispatcher\u002B\u003CWorkAsync\u003Ed__7\u003E","awaiting":["0x2764d986280"],"continuationAddress":"0x2764d98d7b0","stopId":1,"variablesReference":12},{"address":"0x2764d9681a8","status":"WaitingForActivation","asyncMethod":"RunAsync","asyncType":"Dispatch.Dispatching.Dispatcher","typeName":"System.Runtime.CompilerServices.AsyncTaskMethodBuilder\u003CDispatch.Dispatching.DispatchSummary\u003E\u002BAsyncStateMachineBox\u003CDispatch.Dispatching.Dispatcher\u002B\u003CRunAsync\u003Ed__6\u003E","awaiting":["0x2764d98d7b0"],"continuationAddress":"0x2764d9681f8","stopId":1,"variablesReference":13},{"address":"0x2764d9681f8","status":"WaitingForActivation","asyncMethod":"Main","asyncType":"Program","typeName":"System.Runtime.CompilerServices.AsyncTaskMethodBuilder\u003CSystem.Threading.Tasks.VoidTaskResult\u003E\u002BAsyncStateMachineBox\u003CProgram\u002B\u003C\u003CMain\u003E$\u003Ed__0\u003E","awaiting":["0x2764d9681a8"],"stopId":1,"noContinuationReason":"notATask","continuationType":"System.Threading.Tasks.Task\u002BSetOnInvokeMres","variablesReference":14},{"address":"0x2764d986240","status":"WaitingForActivation","typeName":"System.Threading.Tasks.Task","awaiting":[],"continuationAddress":"0x2764d986280","stopId":1,"awaitingEmptyReason":"notAStateMachine","variablesReference":15},{"address":"0x2764d986280","status":"WaitingForActivation","asyncMethod":"ShipAsync","asyncType":"Dispatch.Dispatching.ShipmentPipeline","typeName":"System.Runtime.CompilerServices.AsyncTaskMethodBuilder\u003CSystem.Int32\u003E\u002BAsyncStateMachineBox\u003CDispatch.Dispatching.ShipmentPipeline\u002B\u003CShipAsync\u003Ed__6\u003E","awaiting":["0x2764d986240"],"continuationAddress":"0x2764d9671e8","stopId":1,"variablesReference":16},{"address":"0x2764d98d7b0","status":"WaitingForActivation","typeName":"System.Threading.Tasks.Task\u002BWhenAllPromise","awaiting":[],"continuationAddress":"0x2764d9681a8","stopId":1,"awaitingEmptyReason":"notAStateMachine","variablesReference":17},{"address":"0x2764d999588","status":"WaitingForActivation","typeName":"System.Threading.Tasks.Task\u002BDelayPromiseWithCancellation","awaiting":[],"continuationAddress":"0x2764d9630d8","stopId":1,"awaitingEmptyReason":"notAStateMachine","variablesReference":18}],"total":9,"truncated":false}
```

## 11. `get_variables`  (16:10:42 UTC)

```json
{"variablesReference": 16}
```

```json
{"items":[{"name":"this","value":"{Dispatch.Dispatching.ShipmentPipeline}","type":"Dispatch.Dispatching.ShipmentPipeline","variablesReference":19,"address":"0x2764d9649b0"},{"name":"request","value":"{Dispatch.Model.ShipmentRequest}","type":"Dispatch.Model.ShipmentRequest","variablesReference":20,"address":"0x2764d949570"},{"name":"cancellationToken","value":"{System.Threading.CancellationToken}","type":"System.Threading.CancellationToken","variablesReference":21},{"name":"predecessor","value":"\u0022sh-1038\u0022","type":"System.String","variablesReference":0,"address":"0x2764d949548"},{"name":"retries","value":"0","type":"System.Int32","variablesReference":0}],"total":5,"truncated":false}
```

## 12. `get_variables`  (16:10:42 UTC)

```json
{"variablesReference": 15}
```

```json
{"items":[{"name":"m_taskId","value":"0","type":"System.Int32","variablesReference":0},{"name":"m_action","value":"null","type":"System.Delegate","variablesReference":0},{"name":"m_stateObject","value":"null","type":"System.Object","variablesReference":0},{"name":"m_taskScheduler","value":"null","type":"System.Threading.Tasks.TaskScheduler","variablesReference":0},{"name":"m_stateFlags","value":"33555520","type":"System.Int32","variablesReference":0},{"name":"m_continuationObject","value":"{System.Runtime.CompilerServices.AsyncTaskMethodBuilder\u003CSystem.Int32\u003E\u002BAsyncStateMachineBox\u003CDispatch.Dispatching.ShipmentPipeline\u002B\u003CShipAsync\u003Ed__6\u003E}","type":"System.Runtime.CompilerServices.AsyncTaskMethodBuilder\u003CSystem.Int32\u003E\u002BAsyncStateMachineBox\u003CDispatch.Dispatching.ShipmentPipeline\u002B\u003CShipAsync\u003Ed__6\u003E","variablesReference":22,"address":"0x2764d986280"},{"name":"m_contingentProperties","value":"null","type":"System.Threading.Tasks.Task\u002BContingentProperties","variablesReference":0}],"total":7,"truncated":false}
```

## 13. `get_variables`  (16:10:43 UTC)

```json
{"variablesReference": 12}
```

```json
{"items":[{"name":"this","value":"{Dispatch.Dispatching.Dispatcher}","type":"Dispatch.Dispatching.Dispatcher","variablesReference":23,"address":"0x2764d964a90"},{"name":"reader","value":"{System.Threading.Channels.BoundedChannel\u003CDispatch.Model.ShipmentRequest\u003E\u002BBoundedChannelReader}","type":"System.Threading.Channels.BoundedChannel\u003CDispatch.Model.ShipmentRequest\u003E\u002BBoundedChannelReader","variablesReference":24,"address":"0x2764d964d08"},{"name":"total","value":"60","type":"System.Int32","variablesReference":0},{"name":"cancellationToken","value":"{System.Threading.CancellationToken}","type":"System.Threading.CancellationToken","variablesReference":25},{"name":"request","value":"{Dispatch.Model.ShipmentRequest}","type":"Dispatch.Model.ShipmentRequest","variablesReference":20,"address":"0x2764d949570"},{"name":"retries","value":"0","type":"System.Int32","variablesReference":0},{"name":"dispatched","value":"48","type":"System.Int32","variablesReference":0}],"total":7,"truncated":false}
```

## 14. `get_variables`  (16:10:43 UTC)

```json
{"variablesReference": 10}
```

```json
{"items":[{"name":"this","value":"{Dispatch.Stock.ReplenishmentFeed}","type":"Dispatch.Stock.ReplenishmentFeed","variablesReference":26,"address":"0x2764d960a28"},{"name":"cancellationToken","value":"{System.Threading.CancellationToken}","type":"System.Threading.CancellationToken","variablesReference":27}],"total":2,"truncated":false}
```

## 15. `get_variables`  (16:10:44 UTC)

```json
{"variablesReference": 20}
```

```json
{"items":[{"name":"\u003CId\u003Ek__BackingField","value":"\u0022SH-1051\u0022","type":"System.String","variablesReference":0,"address":"0x2764d9491e0"},{"name":"\u003CCustomer\u003Ek__BackingField","value":"\u0022customer-32\u0022","type":"System.String","variablesReference":0,"address":"0x2764d949208"},{"name":"\u003CCarrier\u003Ek__BackingField","value":"\u0022fastfreight\u0022","type":"System.String","variablesReference":0,"address":"0x2764d949238"},{"name":"\u003CLines\u003Ek__BackingField","value":"{System.Collections.Generic.List\u003CDispatch.Model.ShipmentLine\u003E}","type":"System.Collections.Generic.List\u003CDispatch.Model.ShipmentLine\u003E","variablesReference":28,"address":"0x2764d949440"},{"name":"\u003CAfter\u003Ek__BackingField","value":"\u0022sh-1038\u0022","type":"System.String","variablesReference":0,"address":"0x2764d949548"}],"total":5,"truncated":false}
```

## 16. `get_variables`  (16:10:45 UTC)

```json
{"variablesReference": 19}
```

```json
{"items":[{"name":"\u003Csequencing\u003EP","value":"{Dispatch.Dispatching.SequencingGate}","type":"Dispatch.Dispatching.SequencingGate","variablesReference":29,"address":"0x2764d964680"},{"name":"\u003Cstock\u003EP","value":"{Dispatch.Stock.StockLedger}","type":"Dispatch.Stock.StockLedger","variablesReference":30,"address":"0x2764d960878"},{"name":"\u003Ccarriers\u003EP","value":"{Dispatch.Carriers.CarrierSlots}","type":"Dispatch.Carriers.CarrierSlots","variablesReference":31,"address":"0x2764d9647b0"},{"name":"\u003Cbooking\u003EP","value":"{Dispatch.Carriers.BookingClient}","type":"Dispatch.Carriers.BookingClient","variablesReference":0,"address":"0x2764d9648e0"}],"total":4,"truncated":false}
```

## 17. `get_variables`  (16:10:45 UTC)

```json
{"variablesReference": 23}
```

```json
{"items":[{"name":"\u003Cpipeline\u003EP","value":"{Dispatch.Dispatching.ShipmentPipeline}","type":"Dispatch.Dispatching.ShipmentPipeline","variablesReference":19,"address":"0x2764d9649b0"},{"name":"\u003Coptions\u003EP","value":"{Dispatch.Dispatching.DispatchOptions}","type":"Dispatch.Dispatching.DispatchOptions","variablesReference":32,"address":"0x2764d89ddf0"},{"name":"_dispatched","value":"59","type":"System.Int32","variablesReference":0},{"name":"_lines","value":"115","type":"System.Int32","variablesReference":0},{"name":"_retries","value":"9","type":"System.Int32","variablesReference":0}],"total":5,"truncated":false}
```

## 18. `get_variables`  (16:10:45 UTC)

```json
{"variablesReference": 26}
```

```json
{"items":[{"name":"\u003Cledger\u003EP","value":"{Dispatch.Stock.StockLedger}","type":"Dispatch.Stock.StockLedger","variablesReference":30,"address":"0x2764d960878"}],"total":1,"truncated":false}
```

## 19. `get_variables`  (16:10:48 UTC)

```json
{"variablesReference": 29}
```

```json
{"items":[{"name":"_lock","value":"{System.Object}","type":"System.Object","variablesReference":0,"address":"0x2764d9646a0"},{"name":"_booked","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E","variablesReference":33,"address":"0x2764d9646b8"}],"total":2,"truncated":false}
```

## 20. `get_variables`  (16:10:48 UTC)

```json
{"variablesReference": 32}
```

```json
{"items":[{"name":"\u003CWorkers\u003Ek__BackingField","value":"4","type":"System.Int32","variablesReference":0},{"name":"\u003CProgressEvery\u003Ek__BackingField","value":"10","type":"System.Int32","variablesReference":0}],"total":2,"truncated":false}
```

## 21. `get_variables`  (16:10:49 UTC)

```json
{"variablesReference": 33}
```

```json
{"items":[{"name":"_buckets","value":"{System.Int32[89]}","type":"System.Int32[]","variablesReference":34,"address":"0x2764d987048"},{"name":"_entries","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry[89]}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry[]","variablesReference":35,"address":"0x2764d982628"},{"name":"_fastModMultiplier","value":"207266787345051142","type":"System.UInt64","variablesReference":0},{"name":"_count","value":"60","type":"System.Int32","variablesReference":0},{"name":"_freeList","value":"-1","type":"System.Int32","variablesReference":0},{"name":"_freeCount","value":"0","type":"System.Int32","variablesReference":0},{"name":"_version","value":"60","type":"System.Int32","variablesReference":0},{"name":"_comparer","value":"{System.Collections.Generic.NonRandomizedStringEqualityComparer\u002BOrdinalComparer}","type":"System.Collections.Generic.NonRandomizedStringEqualityComparer\u002BOrdinalComparer","variablesReference":36,"address":"0x2764d801020"},{"name":"_keys","value":"null","type":"System.Collections.Generic.Dictionary\u003CSystem.__Canon, System.__Canon\u003E\u002BKeyCollection","variablesReference":0},{"name":"_values","value":"null","type":"System.Collections.Generic.Dictionary\u003CSystem.__Canon, System.__Canon\u003E\u002BValueCollection","variablesReference":0}],"total":10,"truncated":false}
```

## 22. `get_variables`  (16:10:51 UTC)

```json
{"variablesReference": 35}
```

```json
{"items":[{"name":"[0]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":37},{"name":"[1]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":38},{"name":"[2]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":39},{"name":"[3]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":40},{"name":"[4]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":41},{"name":"[5]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":42},{"name":"[6]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":43},{"name":"[7]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":44},{"name":"[8]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":45},{"name":"[9]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":46},{"name":"[10]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":47},{"name":"[11]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":48},{"name":"[12]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":49},{"name":"[13]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":50},{"name":"[14]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":51},{"name":"[15]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":52},{"name":"[16]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":53},{"name":"[17]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":54},{"name":"[18]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":55},{"name":"[19]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":56},{"name":"[20]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":57},{"name":"[21]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":58},{"name":"[22]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":59},{"name":"[23]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":60},{"name":"[24]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":61},{"name":"[25]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":62},{"name":"[26]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":63},{"name":"[27]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":64},{"name":"[28]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":65},{"name":"[29]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":66},{"name":"[30]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":67},{"name":"[31]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":68},{"name":"[32]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":69},{"name":"[33]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":70},{"name":"[34]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":71},{"name":"[35]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":72},{"name":"[36]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":73},{"name":"[37]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":74},{"name":"[38]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":75},{"name":"[39]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":76},{"name":"[40]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":77},{"name":"[41]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":78},{"name":"[42]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":79},{"name":"[43]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":80},{"name":"[44]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":81},{"name":"[45]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":82},{"name":"[46]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":83},{"name":"[47]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":84},{"name":"[48]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":85},{"name":"[49]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":86},{"name":"[50]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":87},{"name":"[51]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":88},{"name":"[52]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":89},{"name":"[53]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":90},{"name":"[54]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":91},{"name":"[55]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":92},{"name":"[56]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":93},{"name":"[57]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":94},{"name":"[58]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":95},{"name":"[59]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":96},{"name":"[60]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":97},{"name":"[61]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":98},{"name":"[62]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":99},{"name":"[63]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":100},{"name":"[64]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":101},{"name":"[65]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":102},{"name":"[66]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":103},{"name":"[67]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":104},{"name":"[68]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":105},{"name":"[69]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":106},{"name":"[70]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":107},{"name":"[71]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":108},{"name":"[72]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":109},{"name":"[73]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":110},{"name":"[74]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":111},{"name":"[75]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":112},{"name":"[76]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":113},{"name":"[77]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":114},{"name":"[78]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":115},{"name":"[79]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":116},{"name":"[80]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":117},{"name":"[81]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":118},{"name":"[82]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":119},{"name":"[83]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":120},{"name":"[84]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":121},{"name":"[85]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":122},{"name":"[86]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":123},{"name":"[87]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":124},{"name":"[88]","value":"{System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry}","type":"System.Collections.Generic.Dictionary\u003CSystem.String, System.Threading.Tasks.TaskCompletionSource\u003E\u002BEntry","variablesReference":125}],"total":89,"truncated":false}
```

## 23. `get_scopes`  (16:10:55 UTC)

```json
{"frameId": 6}
```

```json
[{"name":"Locals","variablesReference":0}]
```

## 24. `get_variables`  (16:10:57 UTC)

```json
{"variablesReference": 37}
```

```json
{"items":[{"name":"hashCode","value":"1790255710","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1004\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8d73a0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":126,"address":"0x2764d971cf8"}],"total":4,"truncated":false}
```

## 25. `get_variables`  (16:10:59 UTC)

```json
{"variablesReference": 38}
```

```json
{"items":[{"name":"hashCode","value":"2953055124","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1002\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8d2798"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":127,"address":"0x2764d96f9c0"}],"total":4,"truncated":false}
```

## 26. `get_variables`  (16:10:59 UTC)

```json
{"variablesReference": 39}
```

```json
{"items":[{"name":"hashCode","value":"224171769","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1003\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8d4ca8"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":128,"address":"0x2764d96d9d8"}],"total":4,"truncated":false}
```

## 27. `get_variables`  (16:10:59 UTC)

```json
{"variablesReference": 40}
```

```json
{"items":[{"name":"hashCode","value":"3356339651","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1005\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8d9bf0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":129,"address":"0x2764d96dbe0"}],"total":4,"truncated":false}
```

## 28. `get_variables`  (16:11:00 UTC)

```json
{"variablesReference": 41}
```

```json
{"items":[{"name":"hashCode","value":"3759624178","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1008\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8e1170"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":130,"address":"0x2764d96e148"}],"total":4,"truncated":false}
```

## 29. `get_variables`  (16:11:00 UTC)

```json
{"variablesReference": 42}
```

```json
{"items":[{"name":"hashCode","value":"2193540237","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1007\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8dea88"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":131,"address":"0x2764d96e860"}],"total":4,"truncated":false}
```

## 30. `get_variables`  (16:11:00 UTC)

```json
{"variablesReference": 43}
```

```json
{"items":[{"name":"hashCode","value":"1030740823","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1009\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8e3740"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":132,"address":"0x2764d96ff08"}],"total":4,"truncated":false}
```

## 31. `get_variables`  (16:11:01 UTC)

```json
{"variablesReference": 44}
```

```json
{"items":[{"name":"hashCode","value":"4115920074","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1010\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8e5de0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":133,"address":"0x2764d96ba00"}],"total":4,"truncated":false}
```

## 32. `get_variables`  (16:11:01 UTC)

```json
{"variablesReference": 45}
```

```json
{"items":[{"name":"hashCode","value":"1387036719","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1011\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8e84a0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":134,"address":"0x2764d970378"}],"total":4,"truncated":false}
```

## 33. `get_variables`  (16:11:02 UTC)

```json
{"variablesReference": 46}
```

```json
{"items":[{"name":"hashCode","value":"1030806359","type":"System.UInt32","variablesReference":0},{"name":"next","value":"2","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1019\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8ed7d8"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":135,"address":"0x2764d96bcd8"}],"total":4,"truncated":false}
```

## 34. `get_variables`  (16:11:02 UTC)

```json
{"variablesReference": 47}
```

```json
{"items":[{"name":"hashCode","value":"2953120660","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1012\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8eab60"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":136,"address":"0x2764d96ecd0"}],"total":4,"truncated":false}
```

## 35. `get_variables`  (16:11:02 UTC)

```json
{"variablesReference": 48}
```

```json
{"items":[{"name":"hashCode","value":"1790321246","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1014\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8efb88"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":137,"address":"0x2764d97b668"}],"total":4,"truncated":false}
```

## 36. `get_variables`  (16:11:03 UTC)

```json
{"variablesReference": 49}
```

```json
{"items":[{"name":"hashCode","value":"1386971183","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1001\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8cf4b0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":138,"address":"0x2764d97c010"}],"total":4,"truncated":false}
```

## 37. `get_variables`  (16:11:03 UTC)

```json
{"variablesReference": 50}
```

```json
{"items":[{"name":"hashCode","value":"3356405187","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1015\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8f22f0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":139,"address":"0x2764d97c420"}],"total":4,"truncated":false}
```

## 38. `get_variables`  (16:11:03 UTC)

```json
{"variablesReference": 51}
```

```json
{"items":[{"name":"hashCode","value":"627521832","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1016\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8f4a90"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":140,"address":"0x2764d97d478"}],"total":4,"truncated":false}
```

## 39. `get_variables`  (16:11:04 UTC)

```json
{"variablesReference": 52}
```

```json
{"items":[{"name":"hashCode","value":"627456296","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1006\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8dc3b0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":141,"address":"0x2764d96c1c0"}],"total":4,"truncated":false}
```

## 40. `get_variables`  (16:11:06 UTC)

```json
{"variablesReference": 53}
```

```json
{"items":[{"name":"hashCode","value":"2193605773","type":"System.UInt32","variablesReference":0},{"name":"next","value":"12","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1017\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8f7110"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":142,"address":"0x2764d96c420"}],"total":4,"truncated":false}
```

## 41. `get_variables`  (16:11:06 UTC)

```json
{"variablesReference": 54}
```

```json
{"items":[{"name":"hashCode","value":"4115723466","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1020\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8fe828"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":143,"address":"0x2764d97d978"}],"total":4,"truncated":false}
```

## 42. `get_variables`  (16:11:06 UTC)

```json
{"variablesReference": 55}
```

```json
{"items":[{"name":"hashCode","value":"3759689714","type":"System.UInt32","variablesReference":0},{"name":"next","value":"1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1018\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8f9830"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":144,"address":"0x2764d972318"}],"total":4,"truncated":false}
```

## 43. `get_variables`  (16:11:07 UTC)

```json
{"variablesReference": 56}
```

```json
{"items":[{"name":"hashCode","value":"1386840111","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1021\u0022","type":"System.String","variablesReference":0,"address":"0x2764d903c10"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":145,"address":"0x2764d97de80"}],"total":4,"truncated":false}
```

## 44. `get_variables`  (16:11:07 UTC)

```json
{"variablesReference": 57}
```

```json
{"items":[{"name":"hashCode","value":"224040697","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1023\u0022","type":"System.String","variablesReference":0,"address":"0x2764d905df8"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":146,"address":"0x2764d979298"}],"total":4,"truncated":false}
```

## 45. `get_variables`  (16:11:08 UTC)

```json
{"variablesReference": 58}
```

```json
{"items":[{"name":"hashCode","value":"2952924052","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1022\u0022","type":"System.String","variablesReference":0,"address":"0x2764d903748"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":147,"address":"0x2764d96cb58"}],"total":4,"truncated":false}
```

## 46. `get_variables`  (16:11:08 UTC)

```json
{"variablesReference": 59}
```

```json
{"items":[{"name":"hashCode","value":"627325224","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1026\u0022","type":"System.String","variablesReference":0,"address":"0x2764d90d0e0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":148,"address":"0x2764d96cfc8"}],"total":4,"truncated":false}
```

## 47. `get_variables`  (16:11:08 UTC)

```json
{"variablesReference": 60}
```

```json
{"items":[{"name":"hashCode","value":"2193409165","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1027\u0022","type":"System.String","variablesReference":0,"address":"0x2764d90f850"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":149,"address":"0x2764d979708"}],"total":4,"truncated":false}
```

## 48. `get_variables`  (16:11:09 UTC)

```json
{"variablesReference": 61}
```

```json
{"items":[{"name":"hashCode","value":"1790124638","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1024\u0022","type":"System.String","variablesReference":0,"address":"0x2764d908400"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":150,"address":"0x2764d979b78"}],"total":4,"truncated":false}
```

## 49. `get_variables`  (16:11:09 UTC)

```json
{"variablesReference": 62}
```

```json
{"items":[{"name":"hashCode","value":"3356208579","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1025\u0022","type":"System.String","variablesReference":0,"address":"0x2764d90a9e0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":151,"address":"0x2764d97e758"}],"total":4,"truncated":false}
```

## 50. `get_variables`  (16:11:09 UTC)

```json
{"variablesReference": 63}
```

```json
{"items":[{"name":"hashCode","value":"3759493106","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1028\u0022","type":"System.String","variablesReference":0,"address":"0x2764d911ff0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":152,"address":"0x2764d97f9e8"}],"total":4,"truncated":false}
```

## 51. `get_variables`  (16:11:10 UTC)

```json
{"variablesReference": 64}
```

```json
{"items":[{"name":"hashCode","value":"224237305","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1013\u0022","type":"System.String","variablesReference":0,"address":"0x2764d8ed318"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":153,"address":"0x2764d979fe8"}],"total":4,"truncated":false}
```

## 52. `get_variables`  (16:11:10 UTC)

```json
{"variablesReference": 65}
```

```json
{"items":[{"name":"hashCode","value":"1030609751","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1029\u0022","type":"System.String","variablesReference":0,"address":"0x2764d914670"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":154,"address":"0x2764d97ebc8"}],"total":4,"truncated":false}
```

## 53. `get_variables`  (16:11:11 UTC)

```json
{"variablesReference": 66}
```

```json
{"items":[{"name":"hashCode","value":"4115789002","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1030\u0022","type":"System.String","variablesReference":0,"address":"0x2764d916bb0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":155,"address":"0x2764d97fe58"}],"total":4,"truncated":false}
```

## 54. `get_variables`  (16:11:11 UTC)

```json
{"variablesReference": 67}
```

```json
{"items":[{"name":"hashCode","value":"2952989588","type":"System.UInt32","variablesReference":0},{"name":"next","value":"4","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1032\u0022","type":"System.String","variablesReference":0,"address":"0x2764d91b958"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":156,"address":"0x2764d97ee28"}],"total":4,"truncated":false}
```

## 55. `get_variables`  (16:11:12 UTC)

```json
{"variablesReference": 68}
```

```json
{"items":[{"name":"hashCode","value":"3356274115","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1035\u0022","type":"System.String","variablesReference":0,"address":"0x2764d922ab8"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":157,"address":"0x2764d981210"}],"total":4,"truncated":false}
```

## 56. `get_variables`  (16:11:13 UTC)

```json
{"variablesReference": 69}
```

```json
{"items":[{"name":"hashCode","value":"1790190174","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1034\u0022","type":"System.String","variablesReference":0,"address":"0x2764d9205b0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":158,"address":"0x2764d972ae0"}],"total":4,"truncated":false}
```

## 57. `get_variables`  (16:11:13 UTC)

```json
{"variablesReference": 70}
```

```json
{"items":[{"name":"hashCode","value":"2193474701","type":"System.UInt32","variablesReference":0},{"name":"next","value":"19","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1037\u0022","type":"System.String","variablesReference":0,"address":"0x2764d9275e0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":159,"address":"0x2764d972f50"}],"total":4,"truncated":false}
```

## 58. `get_variables`  (16:11:13 UTC)

```json
{"variablesReference": 71}
```

```json
{"items":[{"name":"hashCode","value":"627390760","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1036\u0022","type":"System.String","variablesReference":0,"address":"0x2764d924fc0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":160,"address":"0x2764d981680"}],"total":4,"truncated":false}
```

## 59. `get_variables`  (16:11:14 UTC)

```json
{"variablesReference": 72}
```

```json
{"items":[{"name":"hashCode","value":"1386905647","type":"System.UInt32","variablesReference":0},{"name":"next","value":"5","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1031\u0022","type":"System.String","variablesReference":0,"address":"0x2764d9192d0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":161,"address":"0x2764d980850"}],"total":4,"truncated":false}
```

## 60. `get_variables`  (16:11:14 UTC)

```json
{"variablesReference": 73}
```

```json
{"items":[{"name":"hashCode","value":"3759558642","type":"System.UInt32","variablesReference":0},{"name":"next","value":"21","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1038\u0022","type":"System.String","variablesReference":0,"address":"0x2764d929bb0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":162,"address":"0x2764d982028"}],"total":4,"truncated":false}
```

## 61. `get_variables`  (16:11:15 UTC)

```json
{"variablesReference": 74}
```

```json
{"items":[{"name":"hashCode","value":"4115592394","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1040\u0022","type":"System.String","variablesReference":0,"address":"0x2764d92e780"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":163,"address":"0x2764d9825d0"}],"total":4,"truncated":false}
```

## 62. `get_variables`  (16:11:15 UTC)

```json
{"variablesReference": 75}
```

```json
{"items":[{"name":"hashCode","value":"1030675287","type":"System.UInt32","variablesReference":0},{"name":"next","value":"20","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1039\u0022","type":"System.String","variablesReference":0,"address":"0x2764d92c1b0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":164,"address":"0x2764d980ab0"}],"total":4,"truncated":false}
```

## 63. `get_variables`  (16:11:15 UTC)

```json
{"variablesReference": 76}
```

```json
{"items":[{"name":"hashCode","value":"223909625","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1043\u0022","type":"System.String","variablesReference":0,"address":"0x2764d935af8"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":165,"address":"0x2764d987b18"}],"total":4,"truncated":false}
```

## 64. `get_variables`  (16:11:16 UTC)

```json
{"variablesReference": 77}
```

```json
{"items":[{"name":"hashCode","value":"1386709039","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1041\u0022","type":"System.String","variablesReference":0,"address":"0x2764d938778"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":166,"address":"0x2764d988020"}],"total":4,"truncated":false}
```

## 65. `get_variables`  (16:11:16 UTC)

```json
{"variablesReference": 78}
```

```json
{"items":[{"name":"hashCode","value":"2952792980","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1042\u0022","type":"System.String","variablesReference":0,"address":"0x2764d933390"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":167,"address":"0x2764d985200"}],"total":4,"truncated":false}
```

## 66. `get_variables`  (16:11:16 UTC)

```json
{"variablesReference": 79}
```

```json
{"items":[{"name":"hashCode","value":"3356077507","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1045\u0022","type":"System.String","variablesReference":0,"address":"0x2764d93ab30"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":168,"address":"0x2764d985820"}],"total":4,"truncated":false}
```

## 67. `get_variables`  (16:11:17 UTC)

```json
{"variablesReference": 80}
```

```json
{"items":[{"name":"hashCode","value":"1789993566","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1044\u0022","type":"System.String","variablesReference":0,"address":"0x2764d9382b0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":169,"address":"0x2764d985c90"}],"total":4,"truncated":false}
```

## 68. `get_variables`  (16:11:17 UTC)

```json
{"variablesReference": 81}
```

```json
{"items":[{"name":"hashCode","value":"2193278093","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1047\u0022","type":"System.String","variablesReference":0,"address":"0x2764d93fa08"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":170,"address":"0x2764d97a4e8"}],"total":4,"truncated":false}
```

## 69. `get_variables`  (16:11:17 UTC)

```json
{"variablesReference": 82}
```

```json
{"items":[{"name":"hashCode","value":"224106233","type":"System.UInt32","variablesReference":0},{"name":"next","value":"6","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1033\u0022","type":"System.String","variablesReference":0,"address":"0x2764d91de78"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":171,"address":"0x2764d97b028"}],"total":4,"truncated":false}
```

## 70. `get_variables`  (16:11:19 UTC)

```json
{"variablesReference": 162}
```

```json
{"items":[{"name":"_task","value":"{System.Threading.Tasks.Task}","type":"System.Threading.Tasks.Task","variablesReference":172,"address":"0x2764d982040"}],"total":1,"truncated":false}
```

## 71. `get_variables`  (16:11:20 UTC)

```json
{"variablesReference": 83}
```

```json
{"items":[{"name":"hashCode","value":"4115657930","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1050\u0022","type":"System.String","variablesReference":0,"address":"0x2764d946b38"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":173,"address":"0x2764d98b4e0"}],"total":4,"truncated":false}
```

## 72. `get_variables`  (16:11:20 UTC)

```json
{"variablesReference": 84}
```

```json
{"items":[{"name":"hashCode","value":"1030478679","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1049\u0022","type":"System.String","variablesReference":0,"address":"0x2764d944448"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":174,"address":"0x2764d986160"}],"total":4,"truncated":false}
```

## 73. `get_variables`  (16:11:20 UTC)

```json
{"variablesReference": 85}
```

```json
{"items":[{"name":"hashCode","value":"3694545810","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022sh-1038\u0022","type":"System.String","variablesReference":0,"address":"0x2764d949548"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":175,"address":"0x2764d986228"}],"total":4,"truncated":false}
```

## 74. `get_variables`  (16:11:21 UTC)

```json
{"variablesReference": 86}
```

```json
{"items":[{"name":"hashCode","value":"627194152","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1046\u0022","type":"System.String","variablesReference":0,"address":"0x2764d93d388"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":176,"address":"0x2764d98d7f8"}],"total":4,"truncated":false}
```

## 75. `get_variables`  (16:11:21 UTC)

```json
{"variablesReference": 87}
```

```json
{"items":[{"name":"hashCode","value":"2952858516","type":"System.UInt32","variablesReference":0},{"name":"next","value":"26","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1052\u0022","type":"System.String","variablesReference":0,"address":"0x2764d94b740"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":177,"address":"0x2764d98a068"}],"total":4,"truncated":false}
```

## 76. `get_variables`  (16:11:21 UTC)

```json
{"variablesReference": 88}
```

```json
{"items":[{"name":"hashCode","value":"3759362034","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1048\u0022","type":"System.String","variablesReference":0,"address":"0x2764d941f28"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":178,"address":"0x2764d98bc48"}],"total":4,"truncated":false}
```

## 77. `get_variables`  (16:11:22 UTC)

```json
{"variablesReference": 89}
```

```json
{"items":[{"name":"hashCode","value":"223975161","type":"System.UInt32","variablesReference":0},{"name":"next","value":"28","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1053\u0022","type":"System.String","variablesReference":0,"address":"0x2764d94dc78"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":179,"address":"0x2764d98a380"}],"total":4,"truncated":false}
```

## 78. `get_variables`  (16:11:22 UTC)

```json
{"variablesReference": 90}
```

```json
{"items":[{"name":"hashCode","value":"1790059102","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1054\u0022","type":"System.String","variablesReference":0,"address":"0x2764d950290"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":180,"address":"0x2764d98c0b8"}],"total":4,"truncated":false}
```

## 79. `get_variables`  (16:11:23 UTC)

```json
{"variablesReference": 91}
```

```json
{"items":[{"name":"hashCode","value":"3356143043","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1055\u0022","type":"System.String","variablesReference":0,"address":"0x2764d952a20"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":181,"address":"0x2764d98a7f0"}],"total":4,"truncated":false}
```

## 80. `get_variables`  (16:11:23 UTC)

```json
{"variablesReference": 92}
```

```json
{"items":[{"name":"hashCode","value":"627259688","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1056\u0022","type":"System.String","variablesReference":0,"address":"0x2764d9551a8"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":182,"address":"0x2764d98c528"}],"total":4,"truncated":false}
```

## 81. `get_variables`  (16:11:23 UTC)

```json
{"variablesReference": 93}
```

```json
{"items":[{"name":"hashCode","value":"1030544215","type":"System.UInt32","variablesReference":0},{"name":"next","value":"39","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1059\u0022","type":"System.String","variablesReference":0,"address":"0x2764d95c550"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":183,"address":"0x2764d98e398"}],"total":4,"truncated":false}
```

## 82. `get_variables`  (16:11:24 UTC)

```json
{"variablesReference": 94}
```

```json
{"items":[{"name":"hashCode","value":"3759427570","type":"System.UInt32","variablesReference":0},{"name":"next","value":"41","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1058\u0022","type":"System.String","variablesReference":0,"address":"0x2764d959db0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":184,"address":"0x2764d98ac60"}],"total":4,"truncated":false}
```

## 83. `get_variables`  (16:11:24 UTC)

```json
{"variablesReference": 95}
```

```json
{"items":[{"name":"hashCode","value":"2193343629","type":"System.UInt32","variablesReference":0},{"name":"next","value":"40","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1057\u0022","type":"System.String","variablesReference":0,"address":"0x2764d9577a0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":185,"address":"0x2764d98f3a8"}],"total":4,"truncated":false}
```

## 84. `get_variables`  (16:11:24 UTC)

```json
{"variablesReference": 96}
```

```json
{"items":[{"name":"hashCode","value":"4115461322","type":"System.UInt32","variablesReference":0},{"name":"next","value":"-1","type":"System.Int32","variablesReference":0},{"name":"key","value":"\u0022SH-1060\u0022","type":"System.String","variablesReference":0,"address":"0x2764d95eda0"},{"name":"value","value":"{System.Threading.Tasks.TaskCompletionSource}","type":"System.Threading.Tasks.TaskCompletionSource","variablesReference":186,"address":"0x2764d98f538"}],"total":4,"truncated":false}
```

## 85. `get_variables`  (16:11:27 UTC)

```json
{"variablesReference": 175}
```

```json
{"items":[{"name":"_task","value":"{System.Threading.Tasks.Task}","type":"System.Threading.Tasks.Task","variablesReference":187,"address":"0x2764d986240"}],"total":1,"truncated":false}
```

## 86. `get_variables`  (16:11:27 UTC)

```json
{"variablesReference": 172}
```

```json
{"items":[{"name":"m_taskId","value":"0","type":"System.Int32","variablesReference":0},{"name":"m_action","value":"null","type":"System.Delegate","variablesReference":0},{"name":"m_stateObject","value":"null","type":"System.Object","variablesReference":0},{"name":"m_taskScheduler","value":"null","type":"System.Threading.Tasks.TaskScheduler","variablesReference":0},{"name":"m_stateFlags","value":"117441600","type":"System.Int32","variablesReference":0},{"name":"m_continuationObject","value":"{System.Object}","type":"System.Object","variablesReference":0,"address":"0x2764d8a6f78"},{"name":"m_contingentProperties","value":"null","type":"System.Threading.Tasks.Task\u002BContingentProperties","variablesReference":0}],"total":7,"truncated":false}
```

## 87. `debug_stop`  (16:11:36 UTC)

```json
{"terminate": false}
```

```json
stopped
```

{% endraw %}
