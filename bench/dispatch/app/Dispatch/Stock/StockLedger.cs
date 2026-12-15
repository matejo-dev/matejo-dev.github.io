using Dispatch.Model;

namespace Dispatch.Stock;

/// <summary>
/// Stock on hand per SKU. A reservation takes every line of a shipment at once, or waits for the
/// next replenishment and tries again.
/// </summary>
public sealed class StockLedger
{
    private readonly object _lock = new();
    private readonly Dictionary<string, int> _onHand = new();
    private TaskCompletionSource _replenished = NewSignal();

    public async Task ReserveAsync(IReadOnlyList<ShipmentLine> lines, CancellationToken cancellationToken)
    {
        while (true)
        {
            Task next;
            lock (_lock)
            {
                if (lines.All(l => _onHand.GetValueOrDefault(l.Sku) >= l.Quantity))
                {
                    foreach (var line in lines)
                    {
                        _onHand[line.Sku] -= line.Quantity;
                    }
                    return;
                }
                next = _replenished.Task;
            }
            await next.WaitAsync(cancellationToken);
        }
    }

    public void Replenish(IEnumerable<(string Sku, int Quantity)> deliveries, int ceiling)
    {
        lock (_lock)
        {
            foreach (var (sku, quantity) in deliveries)
            {
                _onHand[sku] = Math.Min(ceiling, _onHand.GetValueOrDefault(sku) + quantity);
            }
            var signal = _replenished;
            _replenished = NewSignal();
            signal.TrySetResult();
        }
    }

    private static TaskCompletionSource NewSignal() => new(TaskCreationOptions.RunContinuationsAsynchronously);
}
