def frontage_bounds(venue, points):
    low, high = points.min(axis=0), points.max(axis=0)
    if venue.startswith('bookstore-'):
        # The removed canopy used to reach this far. Keep the storefront setback
        # and the approved rooftop sign at their original scale and position.
        low[1] = min(low[1], -.48)
    return low, high
