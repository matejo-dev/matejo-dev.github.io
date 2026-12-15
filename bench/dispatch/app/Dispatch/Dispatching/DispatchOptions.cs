namespace Dispatch.Dispatching;

public sealed class DispatchOptions
{
    /// <summary>How many shipments are worked on at the same time.</summary>
    public int Workers { get; init; } = 4;

    /// <summary>Print a progress line every this many dispatched shipments.</summary>
    public int ProgressEvery { get; init; } = 10;
}
