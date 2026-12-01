
class ScanError(Exception):
    pass


# Forward booking workflow
FORWARD = [
    ("Booked & Paid", "pickup", "Picked Up", None),
    ("Picked Up", "hub_in", "In at Origin Hub", "origin"),
    ("In at Origin Hub", "hub_out", "In Transit", "origin"),
    ("In Transit", "hub_in", "In at Destination Hub", "destination"),
    ("In at Destination Hub", "hub_out", "Out for Delivery", "destination"),
    ("Out for Delivery", "deliver", "Delivered", None),
]


# Return booking workflow
# Return booking already has swapped origin and destination hubs.
# Therefore, its scan sequence uses the same hub labels as FORWARD.
RETURN = [
    ("Return Requested", "pickup", "Return Picked Up", None),
    ("Return Picked Up", "hub_in", "Return In at Pickup Hub", "origin"),
    ("Return In at Pickup Hub", "hub_out", "Return In Transit", "origin"),
    ("Return In Transit", "hub_in", "Return In at Drop Hub", "destination"),
    ("Return In at Drop Hub", "hub_out", "Return Out for Delivery", "destination"),
    ("Return Out for Delivery", "deliver", "Returned", None),
]


TABLES = {
    "Forward": FORWARD,
    "Return": RETURN,
}


def expected_hub(place, origin_hub, destination_hub):
    """Return the hub required for the current workflow step."""

    if place == "origin":
        return origin_hub

    if place == "destination":
        return destination_hub

    return None


def decide(direction, status, scan_type, hub, origin_hub, destination_hub):
    """
    Validate a manually supplied scan type.

    Returns:
        ("apply", new_status)
        ("duplicate", current_status)

    Raises ScanError if the scan is invalid.
    """

    if direction not in TABLES:
        raise ScanError(f"Invalid booking direction: {direction}")

    steps = TABLES[direction]

    # Check whether this scan was already completed.
    for _, stype, after, place in steps:
        if after == status and stype == scan_type:
            wanted_hub = expected_hub(
                place, origin_hub, destination_hub
            )

            if wanted_hub is None or wanted_hub == hub:
                return "duplicate", status

    # Validate the next expected step.
    for before, stype, after, place in steps:
        if before != status:
            continue

        if stype != scan_type:
            raise ScanError(
                f"Expected a '{stype}' scan but got '{scan_type}'"
            )

        wanted_hub = expected_hub(
            place, origin_hub, destination_hub
        )

        if wanted_hub and wanted_hub != hub:
            raise ScanError(
                f"This scan must be done at hub {wanted_hub}, not {hub}"
            )

        return "apply", after

    raise ScanError(
        f"No scan is allowed while the booking is '{status}'"
    )


def decide_next(direction, status, hub, origin_hub, destination_hub):
    """
    Automatically determine the next scan action using booking status
    and the agent's current hub.

    Returns:
        (next_scan_type, resulting_status)
    """

    if direction not in TABLES:
        raise ScanError(f"Invalid booking direction: {direction}")

    steps = TABLES[direction]

    for before, scan_type, after, place in steps:
        if before != status:
            continue

        wanted_hub = expected_hub(
            place, origin_hub, destination_hub
        )

        if wanted_hub and wanted_hub != hub:
            raise ScanError(
                f"This scan must happen at hub {wanted_hub}, not {hub}"
            )

        return scan_type, after

    raise ScanError(
        f"No next scan is available while the booking is '{status}'"
    )
