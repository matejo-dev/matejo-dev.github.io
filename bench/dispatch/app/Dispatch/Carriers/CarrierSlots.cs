namespace Dispatch.Carriers;

/// <summary>Each carrier's API takes at most two bookings at a time.</summary>
public sealed class CarrierSlots
{
    private const int SlotsPerCarrier = 2;
    private readonly object _lock = new();
    private readonly Dictionary<string, SemaphoreSlim> _slots = new(StringComparer.OrdinalIgnoreCase);

    public async Task<IDisposable> AcquireAsync(string carrier, CancellationToken cancellationToken)
    {
        SemaphoreSlim slots;
        lock (_lock)
        {
            if (!_slots.TryGetValue(carrier, out slots!))
            {
                slots = new SemaphoreSlim(SlotsPerCarrier, SlotsPerCarrier);
                _slots[carrier] = slots;
            }
        }
        await slots.WaitAsync(cancellationToken);
        return new Slot(slots);
    }

    private sealed class Slot(SemaphoreSlim slots) : IDisposable
    {
        private int _released;

        public void Dispose()
        {
            if (Interlocked.Exchange(ref _released, 1) == 0)
            {
                slots.Release();
            }
        }
    }
}
