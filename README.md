# Groupe E Tariffs for Home Assistant

[![Validate](https://github.com/gaetancollaud/HAGroupeETariffs/actions/workflows/validate.yml/badge.svg)](https://github.com/gaetancollaud/HAGroupeETariffs/actions/workflows/validate.yml)

Dynamic electricity prices from [Groupe E](https://www.groupe-e.ch) (Switzerland) in Home Assistant.
Prices change every 15 minutes and are published the day before (~14:45), so you can plan
consumption, battery charging and EV charging around them.

Data comes from Groupe E's public [tariff API v2](https://groupeeapimanagement.developer.azure-api.net/api-details#api=tariffapiapp-func-prod&operation=tariffs). No account or API key needed.

## Install

Requires Home Assistant **2026.12** or newer.

### Marketplace

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=gaetancollaud&repository=HAGroupeETariffs&category=integration)

1. Install **Groupe E Tariffs** from the Home Assistant marketplace, restart Home Assistant.
2. **Settings → Devices & services → Add integration → Groupe E Tariffs**, pick your tariff.

### Manual

Copy `custom_components/groupe_e_tariffs` into your `<config>/custom_components/`, restart, then step 2 above.

## Entities

One device per tariff (`VARIO` or `DOUBLE`), with three sensors in CHF/kWh:

| Entity | Meaning |
|---|---|
| `sensor.groupe_e_vario_price` | What you pay now: energy + grid |
| `sensor.groupe_e_vario_grid_price` | Grid part only |
| `sensor.groupe_e_vario_feed_in_price` | What you get for exported solar. Unavailable until Groupe E publishes feed-in prices. |

Each sensor updates at every quarter hour. The API is polled once an hour.

### Forecast

Each sensor has a `prices` attribute with every 15-minute slot for today and tomorrow (tomorrow appears after ~14:45):

```yaml
prices:
  - start: "2026-12-06T12:00:00+01:00"
    end: "2026-12-06T12:15:00+01:00"
    value: 0.187
```

Cheapest upcoming slot, as a template:

```jinja
{{ state_attr('sensor.groupe_e_vario_price', 'prices')
   | selectattr('end', 'gt', now().isoformat())
   | sort(attribute='value') | first }}
```

Forecast chart with [Plotly Graph Card](https://github.com/dbuezas/lovelace-plotly-graph-card) (HACS), from 6 h ago to 30 h ahead:

![Forecast chart](assets/forecast-chart.png)

```yaml
type: custom:plotly-graph
hours_to_show: 36
time_offset: 30h
entities:
  - entity: sensor.groupe_e_vario_price
    name: Price forecast
    type: bar
    filters:
      - fn: |
          ({hass}) => {
            const p = hass.states["sensor.groupe_e_vario_price"].attributes.prices || [];
            return { xs: p.map(e => new Date(e.start)), ys: p.map(e => e.value) };
          }
```

Automation trigger when the price goes negative:

```yaml
trigger:
  - trigger: numeric_state
    entity_id: sensor.groupe_e_vario_price
    below: 0
```

The attribute is excluded from the recorder, so it does not bloat your database.

## Energy dashboard

Use `sensor.groupe_e_vario_price` as *Use an entity with current price* for grid consumption, and
`sensor.groupe_e_vario_feed_in_price` for return to grid once available.

## Development

```bash
uv venv --python 3.13 && uv pip install -r requirements_test.txt
.venv/bin/pytest
```

Not affiliated with Groupe E.
