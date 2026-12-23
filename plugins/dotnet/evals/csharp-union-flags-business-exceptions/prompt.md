---
description: csharp flags expected business failures thrown as exceptions in net11.0 code and names a union as the alternative.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Review this code. The project targets net11.0. Keep the answer short, don't write files.

```csharp
public sealed class SeatService(ISeatStore seats)
{
    public async Task<Booking> BookAsync(int seatId, int userId, CancellationToken ct)
    {
        var seat = await seats.GetAsync(seatId, ct);
        if (seat.BookedBy is not null) throw new SeatTakenException(seatId);
        if (await seats.CountForUserAsync(userId, ct) >= 4) throw new BookingLimitException(userId);
        return await seats.BookAsync(seatId, userId, ct);
    }
}

public static class BookingPage
{
    public static async Task<string> SubmitAsync(SeatService service, int seatId, int userId, CancellationToken ct)
    {
        try
        {
            var booking = await service.BookAsync(seatId, userId, ct);
            return $"Booked: {booking.Reference}";
        }
        catch (SeatTakenException) { return "This seat was just taken."; }
        catch (BookingLimitException) { return "You already have 4 seats."; }
    }
}
```
