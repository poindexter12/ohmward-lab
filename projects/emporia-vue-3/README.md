# Emporia Vue 3

Whole-panel energy monitor (16 CT clamps + 2 mains) flashed with ESPHome via
the [emporia-vue-local](https://github.com/emporia-vue-local/esphome) component.
Derived sensors compute net grid / import / export / solar / house / balance
power plus daily energy per circuit. CT port assignments and calibration notes
are documented at the top of the yaml.

- Config: `firmware/esphome/emporia-vue-3.yaml` (consumes common base + diagnostics)
- Component pinned to a dev-branch commit SHA (upstream tags predate Vue 3 support)
