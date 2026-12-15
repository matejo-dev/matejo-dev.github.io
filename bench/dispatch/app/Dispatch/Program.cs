using Dispatch.Carriers;
using Dispatch.Dispatching;
using Dispatch.Spool;
using Dispatch.Stock;
using Microsoft.Extensions.DependencyInjection;

var spoolDirectory = args.Length > 0 ? args[0] : Path.Combine(AppContext.BaseDirectory, "spool");

var services = new ServiceCollection();
services.AddSingleton(new DispatchOptions { Workers = 4, ProgressEvery = 10 });
services.AddSingleton<SpoolReader>();
services.AddSingleton<StockLedger>();
services.AddSingleton<ReplenishmentFeed>();
services.AddSingleton<CarrierSlots>();
services.AddSingleton<BookingClient>();
services.AddSingleton<SequencingGate>();
services.AddSingleton<ShipmentPipeline>();
services.AddSingleton<Dispatcher>();
using var provider = services.BuildServiceProvider();

var requests = provider.GetRequiredService<SpoolReader>().Drain(spoolDirectory);
Console.WriteLine($"read {requests.Count} shipment requests from the spool");

using var stop = new CancellationTokenSource();
var replenishment = provider.GetRequiredService<ReplenishmentFeed>().RunAsync(stop.Token);

var summary = await provider.GetRequiredService<Dispatcher>().RunAsync(requests);
stop.Cancel();
await replenishment;

Console.WriteLine($"dispatched {summary.Dispatched} shipments, {summary.Lines} lines, {summary.Retries} booking retries");
