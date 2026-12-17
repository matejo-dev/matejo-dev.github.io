# quoted

Prices freight shipments for the sales desk.

It keeps the current tariff in memory. Three other systems hand it files:

- `updates/`: the tariff desk drops rate revisions, promotions, customer agreements,
  month-to-date volumes and exchange rates. Each file is applied once and deleted.
- `inbox/`: the sales desk drops one request per file. Each is priced once and deleted.

A quote is one line on standard output.

Run it from this folder with `python -m quoted`. It runs until it is stopped. After a
restart it knows no prices until the tariff desk publishes the whole book again.
