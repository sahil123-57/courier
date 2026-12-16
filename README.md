# CourierFlow: Courier Management App

A courier and parcel tracking app for [Frappe](https://frappeframework.com). Customers book and pay for parcels, print a barcode label and track delivery live. Delivery agents scan the label at each stop, and the system only allows the correct next step. Operations manage hubs, rates and exceptions in Desk.

The customer and agent portal is built entirely with [Frappe UI](https://ui.frappe.io) (Vue 3), with light and dark mode.

## Features

**Customers**
- Book a parcel with sender, recipient, address, weight and service level
- Country, state and city pickers loaded from the database, so any place can be added in Desk
- Live price quote based on country, state, distance and weight
- Pay with Razorpay, with a Sync payment button as a fallback
- Shipping label with a signed QR code, printable only after payment
- Live tracking timeline, and a return request for delivered parcels
- Dashboard and analytics charts

**Delivery agents and warehouse staff**
- Camera-based scanner page (pickup, hub in, hub out, delivered)
- Each scan advances the parcel exactly one legal step. Wrong, out-of-order and wrong-hub scans are rejected
- Proof of delivery with a photo and a drawn signature
- My route page: today's parcels out for delivery, ordered nearest-first, with an Open in Maps link

**Operations (Desk and portal)**
- Manage hubs, delivery agents, service levels, shipping zones and rates in Desk
- Operations page for in-flight parcels, with hold, failed delivery and resume actions

## How it works

- **Status is a state machine driven by scans:** Booked & Paid, Picked Up, In at Origin Hub, In Transit, In at Destination Hub, Out for Delivery, Delivered. A return is a second booking with the hubs swapped, so it walks the same steps in reverse.
- **Append-only log:** every scan writes a Scan Event. The current status is derived from this history and is never edited by hand.
- **Idempotent scans:** a double scan changes nothing.
- **Signed token:** each parcel carries an HMAC-signed, non-guessable token. The label QR and the scanner read the same token.
- **Payment gate:** a parcel cannot be picked up until payment is confirmed, and the label prints only after payment.
- **One payment function:** the checkout success handler, the Sync payment button and the webhook all call `courier.payment.process_payment`. Retries cannot double-charge or create two shipments.
- **Pricing:** a Shipping Rate Card is chosen by lane type (Local, Regional, National, International), worked out from the country and state of both ends. A Shipping Rate for a specific city pair, or zones set on cities, override it.
- **Hubs:** any source and destination can be booked. A place with no hub uses the hub in its state, else the nearest hub.

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Frappe, Python, MariaDB |
| Frontend | Vue 3, Frappe UI 1.3, Vue Router, Tailwind (Frappe UI preset) |
| Maps and codes | Leaflet, qrcode, html5-qrcode |
| Payments | Razorpay (`razorpay_frappe`) |

## Installation

Requirements: a Frappe bench with the `razorpay_frappe` app, and Node.js.

```bash
cd ~/frappe-bench
bench get-app https://github.com/<your-username>/courier
bench --site <your-site> install-app courier
cd apps/courier/frontend && npm install
cd ~/frappe-bench
bench --site <your-site> migrate
./env/bin/bench build --app courier
bench restart
```

`bench migrate` creates the roles, service levels, shipping zones, default rate cards, every country and state, and demo hubs in six Indian cities if you have none. It is safe to run again.

### Required site settings

```bash
# Signs the barcode tokens. Keep it private.
bench --site <your-site> set-config courier_secret "$(openssl rand -hex 24)"
```

In Desk, open **Razorpay Settings** and enter your Razorpay test **API Key** and **API Secret**.

### Optional

- **Email on scan:** needs an outgoing Email Account in Frappe. Scans work without it.
- **Webhook:** point a Razorpay webhook at `/razorpay-api/webhook-handler` on a public URL. Without it, use the Sync payment button.

## Roles

| Role | Can do |
|---|---|
| Courier Customer | Book, pay, track, print labels, return. Given automatically on signup |
| Delivery Agent | Use the scanner and route pages at their hub. Needs a Delivery Agent record |
| Courier Manager | Operations page and Desk management |

## Pages

All pages are under `/courier`: Dashboard, New booking, Analytics, Tracking, Label, Scanner, My route and Operations.

## Development

```bash
cd frontend
npm run dev                                      # dev server
cd ~/frappe-bench && bench build --app courier   # production build
```

## Testing

```bash
bench --site <your-site> set-config allow_tests true
bench --site <your-site> run-tests --app courier
```

The tests cover legal and illegal transitions, idempotent scans, payment before pickup, reverse-flow mirroring, signed tokens, pricing lanes, nearest hub, route ordering, access control, holds and failed deliveries, and the payment hook. The pure-Python tests also run without a site:

```bash
python3 -m unittest courier.tests.test_pricing courier.tests.test_state_machine
```

## Project structure

```
courier/
  courier/
    api.py              endpoints used by the frontend
    state_machine.py    legal scan steps
    scan.py             scan processing, returns, ops actions
    signing.py          signed barcode tokens
    payment.py          Razorpay orders and confirmation
    pricing.py, calc.py price, distance, hubs, route order
    notify.py           optional emails
    setup.py            default data
    courier/doctype/    Booking, Scan Event, Hub, Shipping Rate Card, and others
    tests/
  frontend/
    src/pages/          Dashboard, NewBooking, Tracking, Label, Scanner, Route, Operations, Analytics
    src/components/     AppShell, LocationFields, SignaturePad, RouteMap, and others
```

## Known limits

- The camera works only on `localhost` or HTTPS. On a phone, use an HTTPS tunnel or paste the token.
- Route ordering uses city coordinates, so stops in the same city are grouped.
- The webhook needs a public URL, so local development relies on the Sync payment button.

## License

See [LICENSE](LICENSE).
