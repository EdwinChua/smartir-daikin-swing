# SmartIR Daikin code with swing (11010)

SmartIR climate code **11010**: the same as SmartIR's Daikin code [`1101`](https://github.com/smartHomeHub/SmartIR/blob/master/codes/climate/1101.json) (FTXS / FTXM and other Broadlink-controlled Daikin models), plus **louvre swing** control: vertical, horizontal and both.

- Swing modes: `off` (both louvres stopped where they are), `vertical` (up-down), `horizontal` (side to side), `both` (3D)
- Same operation modes, fan modes and 18 to 30 °C range as 1101
- 2,080 codes (every 1101 code in all four swing versions)
- All four swing modes tested on a Daikin split unit (ARC4xx-style remote) through a Broadlink RM3 Mini

In Home Assistant the AC gets a swing mode control. Through HomeKit Bridge, swing shows up as the **Oscillate** toggle in the AC's fan controls (on/off only).

The ARC4xx remote has no fixed louvre angles: its two louvre buttons start and stop vertical and horizontal swing. Fixed-position values in the louvre nibbles (1-6) were tested and ignored by the unit.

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

Daikin's IR protocol sends the whole AC state in every command. The third frame (19 bytes) holds mode, temperature and fan speed. The low nibble of byte 8 is the vertical louvre and the low nibble of byte 9 the horizontal louvre: `0` stopped, `F` swing. Byte 18 is a checksum (`sum(bytes 0-17) & 0xFF`).

`tools/daikin_swing.py` decodes every Broadlink code in 1101.json, sets both nibbles for each swing mode, recalculates the checksum, re-encodes it and checks that it decodes back to the intended bytes:

```sh
python3 tools/daikin_swing.py 1101.json 11010.json
```

Example (Cool, 25 °C, fan auto), frame 3:

| Swing | Bytes |
|---|---|
| off | `11 da 27 00 00 39 32 00 a0 00 00 06 60 00 00 c1 00 00 44` |
| vertical | `11 da 27 00 00 39 32 00 af 00 00 06 60 00 00 c1 00 00 53` |
| horizontal | `11 da 27 00 00 39 32 00 a0 0f 00 06 60 00 00 c1 00 00 53` |
| both | `11 da 27 00 00 39 32 00 af 0f 00 06 60 00 00 c1 00 00 62` |
