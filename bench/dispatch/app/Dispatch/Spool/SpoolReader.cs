using System.Text.Json;
using Dispatch.Model;

namespace Dispatch.Spool;

/// <summary>
/// Reads the shipment requests the order systems drop in the spool directory. Each file is
/// deleted once read: the spool is a hand-off, not an archive.
/// </summary>
public sealed class SpoolReader
{
    private static readonly JsonSerializerOptions Json = new() { PropertyNameCaseInsensitive = true };

    public List<ShipmentRequest> Drain(string directory)
    {
        var requests = new List<ShipmentRequest>();
        foreach (var file in Directory.EnumerateFiles(directory, "*.json").Order(StringComparer.Ordinal))
        {
            var request = JsonSerializer.Deserialize<ShipmentRequest>(File.ReadAllText(file), Json)
                ?? throw new InvalidDataException($"empty spool file {Path.GetFileName(file)}");
            requests.Add(request);
            File.Delete(file);
        }
        return requests;
    }
}
