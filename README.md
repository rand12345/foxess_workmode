# FoxESS Workmode Switcher

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/custom-components/hacs)

A simple Home Assistant custom integration to control FoxESS inverter work modes via the FoxESS Cloud API.

## Features

- **Work Mode Control**: Switch between different operating modes via a select entity
  - SelfUse
  - Feedin
  - Backup
  - ForceCharge
  - ForceDischarge

- **Real-time Monitoring**: Track your inverter with these sensors
  - Meter Power (grid import/export)
  - Inverter Power (battery charge/discharge)
  - Battery State of Charge (%)

- **Multiple Inverter Support**: Add multiple inverters with different API keys
- **Automation Ready**: Use the work mode selector in automations and scripts

## Installation

### HACS (Recommended)

1. Open HACS in Home Assistant
2. Click the 3 dots in the top right corner
3. Select "Custom repositories"
4. Add this repository URL and select category "Integration"
5. Click "Add"
6. Find "FoxESS Workmode Switcher" in HACS and click "Download"
7. Restart Home Assistant

### Manual Installation

1. Copy the `custom_components/foxess_workmode` folder to your Home Assistant `config/custom_components/` directory
2. Restart Home Assistant

## Configuration

1. Go to **Settings** → **Devices & Services**
2. Click **Add Integration**
3. Search for "FoxESS Workmode Switcher"
4. Enter your configuration:
   - **API Key**: Your FoxESS Cloud API token (get it from the FoxESS Cloud platform personal center)
   - **Device Serial Number**: Your inverter's serial number

### Multiple Inverters

To add multiple inverters:
1. Add the integration once for each inverter
2. Each inverter requires its own API key and device serial number
3. Each inverter will create separate entities with its serial number in the entity ID

## Usage

### Work Mode Selection

Use the `select.foxess_[serial]_work_mode` entity to change the inverter's operating mode:

```yaml
# Example automation
automation:
  - alias: "Switch to Force Charge at night"
    trigger:
      - platform: time
        at: "23:00:00"
    action:
      - service: select.select_option
        target:
          entity_id: select.foxess_xxxxx_work_mode
        data:
          option: "ForceCharge"
```

### Entities Created

For each inverter, the following entities are created:

| Entity | Type | Description |
|--------|------|-------------|
| `select.foxess_{SERIAL}_work_mode` | Select | Control work mode (for automations) |
| `sensor.foxess_{SERIAL}_meter_power` | Sensor | Grid meter power in kW (+ importing, - exporting) |
| `sensor.foxess_{SERIAL}_inverter_power` | Sensor | Battery/inverter power in kW |
| `sensor.foxess_{SERIAL}_battery_soc` | Sensor | Battery state of charge (%) |

## Work Modes Explained

- **SelfUse**: Battery charges from solar, discharges to home load (default mode)
- **Feedin**: Solar energy fed to grid, battery not used
- **Backup**: Battery reserved for backup power only
- **ForceCharge**: Force charge battery from grid (useful during cheap electricity periods)
- **ForceDischarge**: Force discharge battery to grid (useful during peak pricing)

## API Rate Limits

The FoxESS API has rate limits:
- Maximum 1440 calls per day per inverter
- Query interface limited to once per second

This integration polls data every 30 seconds to stay within limits and only sets work mode when you manually change it or trigger it via automation.

## Obtaining Your API Key

1. Log in to [FoxESS Cloud](https://www.foxesscloud.com/)
2. Go to your personal center
3. Generate or copy your API token

## Known Limitations

**Work Mode Reading**: The FoxESS Cloud API only provides the scheduler configuration, not the actual real-time work mode. If you change the mode via modbus or other methods outside this integration, the select entity will show the scheduler configuration, not the actual running mode. The integration only writes to the device when you manually select an option or trigger it via automation.

## Troubleshooting

### Enable Debug Logging First

If you encounter any issues, enable debug logging **first** to help diagnose the problem:

1. Add to your `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.foxess_workmode: debug
```

2. Restart Home Assistant
3. Check the logs at **Settings → System → Logs** or view the `home-assistant.log` file
4. Look for entries containing `foxess_workmode` to see detailed information about API calls, responses, and errors

### Integration fails to load

- Verify your API key is correct (copy it exactly from FoxESS Cloud personal center)
- Check that your device serial number is accurate
- Ensure your Home Assistant instance can reach `https://www.foxesscloud.com/`
- Check the logs for specific error messages:
  - `API returned error code`: The FoxESS API rejected the request (check API key and device SN)
  - `HTTP client error`: Network connectivity issue
  - `Failed to perform initial data refresh`: Unable to get device data on startup

### Common API Errors

- **Error code 41808**: Invalid device serial number or device not associated with your account
- **Error code 41809**: Invalid API token
- **Error code 40000**: Invalid request parameters
- **Connection timeout**: Check your internet connection and firewall settings

### Work mode changes don't take effect

The integration uses the scheduler API to set work modes for the entire day (00:00-23:59). If you have existing scheduler settings in the FoxESS app, they may conflict.

### Viewing Detailed Logs

To see the raw API requests and responses, check the debug logs for:
- `Fetching device data from:` - Shows API endpoint being called
- `Request payload:` - Shows the data being sent to FoxESS
- `Response body:` - Shows the raw response from FoxESS API
- `API returned error code` - Shows specific API error codes and messages

## API Documentation

For more details about the FoxESS API, see the [official documentation](https://www.foxesscloud.com/public/i18n/en/OpenApiDocument.html).

## Support

For issues and feature requests, please use the [GitHub issue tracker](https://github.com/rand12345/foxess_workmode/issues).

## Credits

- Authentication implementation based on [foxessprom](https://github.com/andrewjw/foxessprom)
- FoxESS Cloud API [official documentation](https://www.foxesscloud.com/public/i18n/en/OpenApiDocument.html)

## License

MIT License - This project is provided as-is for personal use.

## Contributing

Contributions are welcome! Please open an issue or pull request on GitHub.
