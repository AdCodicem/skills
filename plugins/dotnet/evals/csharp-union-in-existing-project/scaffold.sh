#!/usr/bin/env bash
# Writes the fixture project into the run's working directory.
set -euo pipefail

cat > 'Library.csproj' <<'FIXTURE'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
</Project>
FIXTURE

cat > 'Loan.cs' <<'FIXTURE'
namespace Library;

public sealed class Loan
{
    public required int Id { get; init; }
    public required int BookId { get; init; }
    public required int MemberId { get; init; }
    public DateOnly DueOn { get; set; }
    public int Renewals { get; set; }
}
FIXTURE

cat > 'ILoanStore.cs' <<'FIXTURE'
namespace Library;

public interface ILoanStore
{
    Task<Loan> GetAsync(int loanId, CancellationToken cancellationToken);
    Task<bool> IsReservedAsync(int bookId, CancellationToken cancellationToken);
    Task SaveAsync(Loan loan, CancellationToken cancellationToken);
}
FIXTURE

cat > 'LoanService.cs' <<'FIXTURE'
namespace Library;

public sealed class LoanService(ILoanStore store, TimeProvider clock)
{
    public async Task<Loan> BorrowAsync(int bookId, int memberId, CancellationToken cancellationToken)
    {
        var loan = new Loan
        {
            Id = 0,
            BookId = bookId,
            MemberId = memberId,
            DueOn = DateOnly.FromDateTime(clock.GetUtcNow().DateTime).AddDays(21),
        };
        await store.SaveAsync(loan, cancellationToken);
        return loan;
    }
}
FIXTURE
