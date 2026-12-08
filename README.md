# SmartIR Daikin code with swing (11010)

SmartIR climate code **11010**: the same as SmartIR's Daikin code [`1101`](https://github.com/smartHomeHub/SmartIR/blob/master/codes/climate/1101.json) (FTXS / FTXM and other Broadlink-controlled Daikin models), plus **vertical swing (louvre)** control.

- Swing modes: `off`, `vertical`
- Same operation modes, fan modes and 18 to 30 °C range as 1101
- 1,040 codes (every 1101 code in a swing-off and a swing-on version)
- Tested on a Daikin split unit through a Broadlink RM3 Mini

In Home Assistant the AC gets a swing control. Through HomeKit Bridge it shows up as the **Oscillate** toggle in the AC's fan controls.

## Install

1. Download the file into SmartIR's codes folder (Terminal & SSH add-on):

   ```sh
   wget -O /homeassistant/custom_components/smartir/codes/climate/11010.json \
     https://raw.githubusercontent.com/EdwinChua/smartir-daikin-swing/main/codes/climate/11010.json
   ```

   On older installs the config folder is `/config` instead of `/homeassistant`.

2. Change `device_code: 1101` to `device_code: 11010` for each AC in your SmartIR config, then restart Home Assistant.

A SmartIR update can remove custom code files. If swing disappears after an update, run step 1 again.

## How it was made

Daikin's IR protocol sends the whole AC state in every command. The third frame (19 bytes) holds mode, temperature and fan speed. The low nibble of byte 8 is the vertical louvre: `0` fixed, `F` swing. Byte 18 is a checksum (`sum(bytes 0-17) & 0xFF`).

`tools/daikin_swing.py` decodes every Broadlink code in 1101.json, sets that nibble to `0` or `F`, recalculates the checksum, re-encodes it and checks that it decodes back to the intended bytes:

```sh
python3 tools/daikin_swing.py 1101.json 11010.json
```

Example (Cool, 25 °C, fan auto), frame 3:

| Swing | Bytes |
|---|---|
| off | `11 da 27 00 00 39 32 00 a0 00 00 06 60 00 00 c1 00 00 44` |
| vertical | `11 da 27 00 00 39 32 00 af 00 00 06 60 00 00 c1 00 00 53` |
