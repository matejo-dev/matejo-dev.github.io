namespace Dispatch.Model;

/// <summary>One line of a shipment: a stock-keeping unit and how many of it.</summary>
public sealed record ShipmentLine(string Sku, int Quantity);

/// <summary>
/// A request to ship goods to a customer, as the order systems write it to the spool.
/// <see cref="After"/> names a shipment that must be booked first (a split delivery ships its
/// second part after the first).
/// </summary>
public sealed record ShipmentRequest(
    string Id,
    string Customer,
    string Carrier,
    IReadOnlyList<ShipmentLine> Lines,
    string? After);
