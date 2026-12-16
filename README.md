# CourierFlow

A courier app built on Frappe. Customers book a parcel, pay online, print a label and track the parcel. Delivery agents scan the label at every stop. The admin manages hubs and prices.

The customer and agent screens are built only with [Frappe UI](https://ui.frappe.io). They work in light mode and dark mode.

Repository: https://github.com/sahi123-57/courier

## What it can do

**Customer**
- Book a parcel with sender, receiver, address, weight and service type
- Choose any country, state and city
- See the price before paying
- Pay with Razorpay
- Print a shipping label with a QR code
- Track the parcel live
- Return a delivered parcel
- See a dashboard and charts

**Delivery agent**
- Scan the label with the phone or laptop camera
- Scan at pickup, hub in, hub out and delivery
- Take a photo and a signature as proof of delivery
- See today's route, nearest stop first

**Admin**
- Add hubs, agents, countries, states and prices in Desk
- See all parcels on the way
- Hold a parcel, mark a failed delivery or resume it

## How it works

1. The customer books a parcel and pays.
2. After payment, the parcel gets a secret signed code. This code is in the QR code on the label.
3. The agent scans the label. The app allows only the next correct step:
   Booked & Paid, Picked Up, In at Origin Hub, In Transit, In at Destination Hub, Out for Delivery, Delivered.
4. A wrong step, a wrong hub or a fake code is rejected.
5. Scanning the same step twice changes nothing.
6. Every scan is saved in a log. The parcel status comes from this log and cannot be edited by hand.
7. A return is a new booking that goes the same way in the opposite direction.

Payment rules:
- A parcel cannot be picked up before payment is confirmed.
- The label prints only after payment.
- A payment retry cannot charge twice or create two shipments.

Price rules:
- The price depends on the country, the state, the distance and the weight.
- Parcels in the same city, the same state, the same country or another country are priced differently.
- If a city has no hub, the nearest hub is used. So any place can be booked.

## Tech used

| Part | Tool |
|---|---|
| Backend | Frappe, Python, MariaDB |
| Frontend | Vue 3, Frappe UI, Vue Router |
| Map and codes | Leaflet, qrcode, html5-qrcode |
| Payment | Razorpay |

## Install

You need a Frappe bench, Node.js and the `razorpay_frappe` app.

```bash
cd ~/frappe-bench
bench get-app https://github.com/sahi123-57/courier
bench --site <your-site> install-app courier
cd apps/courier/frontend && npm install
cd ~/frappe-bench
bench --site <your-site> migrate
./env/bin/bench build --app courier
bench restart
```

Running `migrate` adds the roles, prices, countries, states and demo hubs. It is safe to run again.

## Set up

Create a secret key for the QR codes:

```bash
bench --site <your-site> set-config courier_secret "$(openssl rand -hex 24)"
```

In Desk, open Razorpay Settings and enter your Razorpay test API Key and API Secret.

## Roles

| Role | What the person can do |
|---|---|
| Courier Customer | Book, pay, track and return. Given automatically when someone signs up |
| Delivery Agent | Scan parcels and see the route. Needs a Delivery Agent record with a hub |
| Courier Manager | See all parcels and manage the data |

## Screens

All screens open under `/courier`:
Dashboard, New booking, Analytics, Tracking, Label, Scanner, My route and Operations.

## Run the tests

```bash
bench --site <your-site> set-config allow_tests true
bench --site <your-site> run-tests --app courier
```

The tests check:
- correct and wrong scan steps
- double scans
- payment before pickup
- the return flow
- the secret code
- prices and the nearest hub
- who can see which booking
- holds and failed deliveries

## Folder map

```
courier/
  courier/
    api.py            the functions the screens call
    state_machine.py  the allowed scan steps
    scan.py           handles each scan
    signing.py        the secret QR code
    payment.py        Razorpay payment
    pricing.py        price and hub
    calc.py           distance and route maths
    tests/            the tests
  frontend/
    src/pages/        the screens
    src/components/   shared parts
```

## Good to know

- The camera works only on `localhost` or on an HTTPS address.
- Route order uses city positions, so stops in one city are grouped.
- Razorpay webhooks need a public address. On a local computer, use the Sync payment button.

## License

See the [LICENSE](LICENSE) file.
