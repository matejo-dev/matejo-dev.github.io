using System.Threading.Channels;
using Dispatch.Model;

namespace Dispatch.Dispatching;

public sealed record DispatchSummary(int Dispatched, int Lines, int Retries);

/// <summary>Feeds the requests to a fixed number of workers and waits until all are dispatched.</summary>
public sealed class Dispatcher(ShipmentPipeline pipeline, DispatchOptions options)
{
    private int _dispatched;
    private int _lines;
    private int _retries;

    public async Task<DispatchSummary> RunAsync(IReadOnlyList<ShipmentRequest> requests, CancellationToken cancellationToken = default)
    {
        var queue = Channel.CreateBounded<ShipmentRequest>(options.Workers * 2);
        var workers = Enumerable.Range(0, options.Workers)
            .Select(_ => WorkAsync(queue.Reader, requests.Count, cancellationToken))
            .ToArray();

        foreach (var request in requests)
        {
            await queue.Writer.WriteAsync(request, cancellationToken);
        }
        queue.Writer.Complete();

        await Task.WhenAll(workers);
        return new DispatchSummary(_dispatched, _lines, _retries);
    }

    private async Task WorkAsync(ChannelReader<ShipmentRequest> reader, int total, CancellationToken cancellationToken)
    {
        await foreach (var request in reader.ReadAllAsync(cancellationToken))
        {
            var retries = await pipeline.ShipAsync(request, cancellationToken);
            Interlocked.Add(ref _lines, request.Lines.Count);
            Interlocked.Add(ref _retries, retries);
            var dispatched = Interlocked.Increment(ref _dispatched);
            if (dispatched % options.ProgressEvery == 0)
            {
                Console.WriteLine($"  dispatched {dispatched}/{total}");
            }
        }
    }
}
