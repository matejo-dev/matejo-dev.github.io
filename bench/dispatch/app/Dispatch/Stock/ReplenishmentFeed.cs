namespace Dispatch.Stock;

/// <summary>Stand-in for the warehouse feed: a delivery of every SKU at a fixed interval.</summary>
public sealed class ReplenishmentFeed(StockLedger ledger)
{
    private static readonly string[] Skus =
        ["CHAIR-01", "CHAIR-02", "DESK-10", "DESK-12", "LAMP-03", "LAMP-05", "SHELF-20", "SHELF-22"];

    private const int Ceiling = 40;

    public async Task RunAsync(CancellationToken cancellationToken)
    {
        try
        {
            while (true)
            {
                ledger.Replenish(Skus.Select(sku => (sku, 6)), Ceiling);
                await Task.Delay(TimeSpan.FromMilliseconds(150), cancellationToken);
            }
        }
        catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested)
        {
        }
    }
}
