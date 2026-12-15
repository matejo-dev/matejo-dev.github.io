namespace Dispatch.Dispatching;

/// <summary>
/// Lets a shipment wait until another one is booked. Either side may come first: a waiter
/// registers interest, a booking completes it.
/// </summary>
public sealed class SequencingGate
{
    private readonly object _lock = new();
    private readonly Dictionary<string, TaskCompletionSource> _booked = new();

    public Task WhenBookedAsync(string shipmentId, CancellationToken cancellationToken)
    {
        lock (_lock)
        {
            return Entry(shipmentId).Task.WaitAsync(cancellationToken);
        }
    }

    public void MarkBooked(string shipmentId)
    {
        lock (_lock)
        {
            Entry(shipmentId).TrySetResult();
        }
    }

    private TaskCompletionSource Entry(string shipmentId)
    {
        if (!_booked.TryGetValue(shipmentId, out var entry))
        {
            entry = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
            _booked[shipmentId] = entry;
        }
        return entry;
    }
}
