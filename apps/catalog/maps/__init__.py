"""The map of each locality: its centre and what is around it, fetched from OpenStreetMap once and
kept, so no page load asks OpenStreetMap for it. `fetching` gets and stores; readers use
`catalog.selectors.area_maps`."""
