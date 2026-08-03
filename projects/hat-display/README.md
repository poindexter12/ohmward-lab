# Hat Display (HAT OS v1.0)

ESP32 + ILI9341 320x240 marquee displays worn on hats. The family package
`firmware/esphome/hat-display.yaml` carries the full firmware (display lambda,
marquee/footer RGB controls, fonts, web server, kitchen wifi); each unit yaml
is a ~14-line overlay (name + API key).

| Device name | Config |
|-------------|--------|
| `hat-primary-left` | root `/hat-primary-left.yaml` (instance) |
| `hat-secondary-right` | root `/hat-secondary-right.yaml` (instance) |

Adding a unit: copy a root instance yaml, change `name`/`friendly_name`/key
secret, add the `<name>__encryption-key` secret on thomas.
