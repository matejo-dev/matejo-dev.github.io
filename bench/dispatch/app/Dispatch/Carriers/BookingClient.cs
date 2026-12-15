using Dispatch.Model;

namespace Dispatch.Carriers;

public sealed class TransientBookingException(string message) : Exception(message);

/// <summary>
/// Stand-in for the carriers' booking APIs: some latency, and now and then a transient refusal
/// that succeeds when retried.
/// </summary>
public sealed class BookingClient
{
    public async Task BookAsync(ShipmentRequest request, int attempt, CancellationToken cancellationToken)
    {
        await Task.Delay(TimeSpan.FromMilliseconds(25), cancellationToken);
        if (attempt == 1 && StableHash(request.Id) % 6 == 0)
        {
            throw new TransientBookingException($"{request.Carrier} asked to retry {request.Id}");
        }
    }

    private static int StableHash(string value)
    {
        var hash = 17;
        foreach (var c in value)
        {
            hash = unchecked(hash * 31 + c);
        }
        return hash & int.MaxValue;
    }
}
