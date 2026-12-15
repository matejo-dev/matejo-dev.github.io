using Dispatch.Carriers;
using Dispatch.Model;
using Dispatch.Stock;

namespace Dispatch.Dispatching;

/// <summary>
/// The steps one shipment goes through: wait for the shipment it follows, reserve its stock,
/// take one of the carrier's booking slots, book it.
/// </summary>
public sealed class ShipmentPipeline(
    SequencingGate sequencing,
    StockLedger stock,
    CarrierSlots carriers,
    BookingClient booking)
{
    private const int MaxAttempts = 4;

    /// <returns>How many booking attempts had to be repeated.</returns>
    public async Task<int> ShipAsync(ShipmentRequest request, CancellationToken cancellationToken)
    {
        if (request.After is { } predecessor)
        {
            await sequencing.WhenBookedAsync(predecessor, cancellationToken);
        }

        await stock.ReserveAsync(request.Lines, cancellationToken);

        int retries;
        using (await carriers.AcquireAsync(request.Carrier, cancellationToken))
        {
            retries = await BookAsync(request, cancellationToken);
        }

        sequencing.MarkBooked(request.Id);
        return retries;
    }

    private async Task<int> BookAsync(ShipmentRequest request, CancellationToken cancellationToken)
    {
        for (var attempt = 1; ; attempt++)
        {
            try
            {
                await booking.BookAsync(request, attempt, cancellationToken);
                return attempt - 1;
            }
            catch (TransientBookingException) when (attempt < MaxAttempts)
            {
                await Task.Delay(TimeSpan.FromMilliseconds(40 * attempt), cancellationToken);
            }
        }
    }
}
