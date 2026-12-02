# AMB Bellinzona

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=uschti&repository=ha-amb-bellinzona&category=integration)

Community integration by [@uschti](https://github.com/uschti) (Andrea Pellegrini). Data comes from AMB's public API and is published with AMB's consent; this is not an official AMB or Home Assistant product.

Home Assistant integration for the dynamic electricity tariff ([Tariffa Dinamica](https://www.amb.ch/approfondimenti/tariffa-dinamica/)) of Azienda Multiservizi Bellinzona (AMB). It tells you whether the current tariff is high or low, when it changes next, and shows today's (and, from 12:30, tomorrow's) high- and low-tariff periods in two calendars, so you can run boilers, heat pumps or EV chargers in the cheap slots.

Only the AMB "Tariffa Dinamica" product is supported. From 2027 AMB's standard tariff is a single rate, so there is nothing to schedule for it.

## Installation

Home Assistant 2026.3 or later is required. The Marketplace is built into Home Assistant from 2026.11; on older versions install through HACS.

### Marketplace (Home Assistant 2026.11 or later)

1. Select the "Open in the Marketplace" button above, or go to Settings → Marketplace and search for "AMB Bellinzona".
2. Download it and restart Home Assistant.

If the integration is not listed yet, add this repository from the button above (or as a custom repository: `https://github.com/uschti/ha-amb-bellinzona`, type "Integration").

### HACS (older Home Assistant versions)

1. In HACS open the three-dot menu, then "Custom repositories".
2. Add `https://github.com/uschti/ha-amb-bellinzona` with category "Integration".
3. Search for "AMB Bellinzona", download it and restart Home Assistant.

### Manual

Copy `custom_components/amb_bellinzona` into the `custom_components` directory of your Home Assistant configuration and restart.

## Configuration

Go to Settings → Devices & services → Add integration → "AMB Bellinzona". There are no fields to fill in; only one instance can be configured.

## Entities

All entities belong to the "AMB Bellinzona" device. The entity IDs below are the English ones; Home Assistant names new entities in its system language, so an Italian installation gets for example `calendar.amb_bellinzona_tariffa_alta`.

| Entity | Type | Description |
| --- | --- | --- |
| `sensor.amb_bellinzona_tariff` | enum | Current tariff: `high` or `low`. Its `periods` attribute lists today's and tomorrow's periods for dashboard charts (see below); it is not stored in the history database |
| `sensor.amb_bellinzona_next_tariff_change` | timestamp | When the tariff changes next (the frontend shows it as a live countdown) |
| `calendar.amb_bellinzona_high_tariff` | calendar | One event per high-tariff period of today and, once AMB publishes it, tomorrow; `on` during a high-tariff period |
| `calendar.amb_bellinzona_low_tariff` | calendar | The same for the low-tariff periods; `on` during a low-tariff period |

## How data is fetched

Data comes from AMB's official public API through the [`amb-bellinzona`](https://pypi.org/project/amb-bellinzona/) library. AMB publishes tomorrow's schedule by 12:00, so the integration makes one call per day at a random minute between 12:30 and 13:30 Swiss time. If a request fails it retries after 1, 5 and 15 minutes, then every 30 minutes; if AMB has not published tomorrow yet, it checks again every 30 minutes. The schedule is cached on disk, so restarts do not trigger new calls. If the very first setup cannot reach the API, Home Assistant retries the setup with its own backoff until it succeeds.

## Automation example

```yaml
triggers:
  - trigger: state
    entity_id: sensor.amb_bellinzona_tariff
    to: "low"
actions:
  - action: switch.turn_on
    target:
      entity_id: switch.boiler
```

The calendar works with the calendar trigger too, for example to start something when a high-tariff period ends:

```yaml
triggers:
  - trigger: calendar
    event: end
    entity_id: calendar.amb_bellinzona_high_tariff
actions:
  - action: switch.turn_on
    target:
      entity_id: switch.washing_machine
```

## Dashboard chart

The `periods` attribute of the tariff sensor holds the high- and low-tariff periods from today's midnight on (tomorrow is added once AMB publishes it, around 12:30), for example:

```yaml
periods:
  - start: "2026-11-14T07:00:00+01:00"
    end: "2026-11-14T16:30:00+01:00"
    tariff: high
  - start: "2026-11-14T16:30:00+01:00"
    end: "2026-11-14T20:00:00+01:00"
    tariff: low
```

With [ApexCharts Card](https://github.com/RomRider/apexcharts-card) (install it from the Marketplace, type "Dashboard") this card shows today and tomorrow, with the high-tariff periods in red and a line at the current time; tomorrow stays empty until AMB publishes it. Replace the entity ID with yours (on an Italian installation it is `sensor.amb_bellinzona_tariffa`).

```yaml
type: custom:apexcharts-card
header:
  show: true
  title: AMB tariff, today and tomorrow
  show_states: false
graph_span: 2d
span:
  start: day
now:
  show: true
  label: Now
yaxis:
  - min: 0
    max: 1
    show: false
series:
  - entity: sensor.amb_bellinzona_tariff
    name: High tariff
    type: area
    curve: stepline
    color: "#e53935"
    # Leave tomorrow empty until AMB publishes it, instead of drawing it as low tariff.
    extend_to: false
    data_generator: |
      const periods = entity.attributes.periods ?? [];
      const value = (p) => (p.tariff === "high" ? 1 : 0);
      const points = periods.map((p) => [new Date(p.start).getTime(), value(p)]);
      const last = periods.at(-1);
      if (last) points.push([new Date(last.end).getTime(), value(last)]);
      return points;
```

Without custom cards, add the two calendars to a calendar card (day or list view): each tariff period appears as an event.

## Migrating from `amb_dynamic_energy`

This integration replaces the old `amb_dynamic_energy` component, which used a third-party proxy. To migrate:

1. Update the repository through HACS (the old and the new integration ship in the same repository).
2. Delete the old "AMB Dynamic Energy" integration entry in Settings → Devices & services.
3. Delete the leftover `custom_components/amb_dynamic_energy` folder.
4. Restart Home Assistant.
5. Add "AMB Bellinzona" in Settings → Devices & services.

Entity IDs changed (the old three sensors, `last_calculated` and `chart_data` are gone; the `periods` attribute replaces `chart_data`), so update your automations and dashboards to the entities listed above.

## Removal

Delete the integration from Settings → Devices & services, then remove it from the Marketplace (or HACS) and restart.

## License

MIT
