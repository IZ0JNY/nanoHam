# nanoHam Console — User manual

nanoHam Console is the Windows program that reads **one NanoHam** and shows its measurements: voltages, currents,
temperatures, PTT and other logic states. It also drives the two outputs. The NanoHam reaches the PC over **optical
fiber**, over **Wi-Fi**, or both. The program logs the measurements to CSV files and **analyses** them later, over
whole days. Everything runs on the PC: no internet, no keys, no accounts.

This manual covers version **0.6** and later. The program is in Italian or English (choose bottom left); the
screenshots here are in English.

![The Measurements page](docs/img/en/01-misure.png)

---

## Contents

1. [What you need](#what-you-need)
2. [Without fiber: direct USB-serial cable](#without-fiber-direct-usb-serial-cable)
3. [Installation](#installation)
4. [First-time setup](#first-time-setup)
5. [The window](#the-window)
6. [Measurements page](#measurements-page)
7. [Charts page](#charts-page)
8. [Settings page](#settings-page)
9. [Log page](#log-page)
10. [Analysis page](#analysis-page)
11. [Alarms](#alarms)
12. [Name and serial number](#name-and-serial-number)
13. [USB serial monitor commands](#usb-serial-monitor-commands)
14. [Where settings are stored](#where-settings-are-stored)
15. [Troubleshooting](#troubleshooting)
16. [Quick reference](#quick-reference)

---

## What you need

**Hardware**

| Part | What it is for |
|---|---|
| NanoHam (Arduino Nano ESP32), hardware 1.1 or later | reads the sensors and sends the measurements |
| TEL0153 fiber module on the NanoHam | sends the measurements on the fiber |
| Duplex SC-SC single-mode 9/125 fiber (e.g. OS2) | links NanoHam and PC, isolated and immune to RF |
| Second TEL0153 module near the PC | receives the fiber |
| 3.3 V USB-serial cable (e.g. Waveshare USB TO TTL with FT232RNL) | brings the fiber into the PC as a COM port |
| Or: a 2.4 GHz Wi-Fi network | the NanoHam joins the home or station network |
| Without fiber: the same 3.3 V USB-serial cable, wired straight to the NanoHam | see [Without fiber](#without-fiber-direct-usb-serial-cable) |

Fiber is the best choice near transmitters: it is immune to RF and keeps the NanoHam isolated from the PC. Wi-Fi is
handy when the PC is far away or in another room.

**Software**

- Windows 10 or 11, 64-bit. Python is not needed.
- NanoHam firmware with Wi-Fi and network search (1 December 2026 or later). Without Wi-Fi in the firmware the fiber
  still works, the Wi-Fi part just stays empty.

---

## Without fiber: direct USB-serial cable

**With the fiber the Waveshare converter is always needed**: it connects the PC-side TEL0153 to the PC's USB.
**Without fiber it is only needed for the [first-time setup](#first-time-setup)**: a new NanoHam has no Wi-Fi
network, and the network name and password reach it from the PC over a cable. The NanoHam's own USB also works
instead of the converter. Afterwards the NanoHam joins the Wi-Fi by itself at every power-on and the cable comes off.

If you do not want the fiber, connect the NanoHam to the PC with a 3.3 V USB-serial cable, the same one used on the
PC side with the fiber: the **Waveshare USB TO TTL (D)**, with the FTDI FT232RNL chip. Another 3.3 V USB-serial cable
also works, but this is the tested one. It is sold for example on Amazon: <https://www.amazon.it/dp/B0CTK7YZQK>.

![Waveshare USB TO TTL (D)](docs/img/waveshare-usb-ttl.jpg)

The cable takes the place of the TEL0153 module on the NanoHam, on the same pins. Unplug the TEL0153: two devices on
the same pins do not work.

| Waveshare cable | NanoHam |
|---|---|
| selector on **3V3** (never 5V) | |
| GND (black) | GND |
| TXD (green) | D0 (RX) |
| RXD (blue) | D1 (TX) |
| VCC (red) | **leave unconnected**: the NanoHam has its own supply |

- TX and RX cross over: the cable's TXD goes to the NanoHam's RX (D0) and vice versa.
- The selector must be on **3V3**: the Nano ESP32 pins do not take 5 V.
- The wire colours are the ones printed on the cable: check the label on yours.
- For the program it is the same as the fiber: the FTDI cable is found by itself and the state is **LINK OPTICAL**.
- Without fiber the PC and the NanoHam are no longer isolated (common ground) and the cable picks up RF. Near
  transmitters use a short cable, or Wi-Fi.

**The Nano ESP32's own USB is not for reading the measurements**: it is for the first configuration, uploading firmware and calibration. Opening and closing that port can leave the board stuck in the bootloader (another COM port appears): press the reset button once.

---

## Installation

1. Open the releases page: <https://github.com/IZ0JNY/nanoHam/releases>.
2. Download **nanoHamConsole-Setup-<version>.exe**.
3. Run it. Windows may say "Windows protected your PC" because the program is not signed: click
   **More info → Run anyway**.
4. Follow the setup. No administrator rights are needed. The program is in the Start menu and, if you ask for it,
   on the Desktop.

**nanoHamConsole.exe** is the portable version: it runs without installing, e.g. from a USB stick.

To update, install the new version over the old one. Settings, charts and logs are kept. The old "NanoHam PC" is
replaced and its settings are copied over by themselves.

---

## First-time setup

You do it once, with the NanoHam powered on. First install nanoHam Console (see [Installation](#installation)).

**1. Connect the NanoHam to the PC.** Pick one of three ways:

| You have… | Connect |
|---|---|
| **the fiber** | TEL0153 on the NanoHam → fiber → PC-side TEL0153 → Waveshare converter → PC USB. With the fiber the converter is always needed. |
| **no fiber, the Waveshare converter** | the converter straight onto the NanoHam's D0/D1 pins (see [Without fiber](#without-fiber-direct-usb-serial-cable)) |
| **no fiber, no converter** | the Nano ESP32's USB cable: go to step **6** |

**2. Open nanoHam Console.** The program finds the converter by itself (FTDI, CP210x, CH340, Prolific) and opens
it. After a few seconds **LINK OPTICAL** appears top left, in green, and the measurements arrive.
If not, go to **Settings → Link**, choose the converter's COM port and press **Connect**.

**3. Name the NanoHam.** In **Settings → NanoHam** type the **Name** (e.g. `10GHz`) and press
**Save and send to the NanoHam**. The name is stored in the board: every PC recognises it that way. There you also
see the **Factory code**, the serial number.

**4. Put the NanoHam on the network** (if you want Wi-Fi):

1. In **Link** click **Fiber and Wi-Fi**.
2. Press **Find networks**: after a few seconds the networks the NanoHam sees appear, strongest first, with signal
   bars. Click yours (2.4 GHz only).
3. Type the network **Password**.
4. Type the **Network name** (e.g. `nanoham-10g`): the PC will find it as `nanoham-10g.local`.
5. Press **Save and send to the NanoHam**. "Saved and sent to the NanoHam" appears.
6. After about ten seconds "Connected to «your network»" appears below with the signal, and the state at the top
   becomes **LINK OPTICAL + Wi-Fi**.

**5. Choose how to stay.**

- **With the fiber**: keep **Fiber and Wi-Fi** (this PC reads the fiber, another PC can read it over Wi-Fi) or
  choose **Optical fiber** to switch the NanoHam's Wi-Fi off.
- **Without fiber, with the converter**: click **Wi-Fi**, press **Save and send to the NanoHam** and confirm. The
  PC moves to the Wi-Fi by itself: the state becomes **LINK Wi-Fi**. You can now unplug the converter.

**6. No fiber and no converter: from the NanoHam's USB.**

1. Plug the Nano ESP32's USB into the PC and open the Arduino IDE serial monitor (115200 baud, line ending "newline").
2. Type, one at a time:
   ```
   WIFI SSID your-network
   WIFI PASS your-password
   WIFI NAME nanoham-10g
   LABEL 10GHz
   WIFI MODE WIFI
   WIFI
   ```
   The last one shows the state: after a few seconds it must say connected, with the IP address.
3. Close the monitor and unplug the USB. If the NanoHam no longer transmits (another COM port appears for the
   Nano), press the reset button **once**.
4. In nanoHam Console, **Settings → Link**: click **Wi-Fi**, type the same **Network** and **Network name**, leave
   the password empty and press **Save and send to the NanoHam**.
5. After a few seconds the state becomes **LINK Wi-Fi**. If the PC cannot find `nanoham-10g.local`, type the
   address shown by the `WIFI` command in **IP address**.

From now on the NanoHam rejoins the network by itself at every power-on. The converter or the USB are needed again
only to change network when the saved one is gone.

---

## The window

- **Left column**: NanoHam name, link state, serial number (S/N), version and language.
- **Tabs at the top**: Measurements, Charts, Settings, Log, Analysis.
- **Window title**: the NanoHam name; with an active alarm it starts with **ALARM** and the list.

**Link state**

| State | Colour | Meaning |
|---|---|---|
| LINK OPTICAL | green | data arrives from the fiber |
| LINK OPTICAL + Wi-Fi | green | data arrives from the fiber and the NanoHam is also on the Wi-Fi network (another PC can read it there) |
| LINK Wi-Fi | green | data arrives from the Wi-Fi |
| NO DATA | orange | port open but nothing for more than 1 s: fiber, modules or NanoHam |
| ERROR | red | COM port cannot be opened, or NanoHam not reachable on the network; retried every 2 s |
| NO PORT | grey | no port or address chosen |
| OFF | grey | the NanoHam is switched off in Settings ("On" unticked) |

---

## Measurements page

At the top, the **Link state** box shows:

- how data arrives: "Optical fiber · COM9" or "Wi-Fi · nanoham-10g.local:4000";
- lines per second, good lines and discarded lines (a discarded line is a disturbed byte: a few are normal);
- the NanoHam's Wi-Fi: connected, IP, signal in dBm.

Below, one **tile per active channel**:

- **analog channels**: large value, unit, bar against full scale, thresholds below. The blue tag (e.g. "15 bit") is
  set in Settings;
- **logic channels** (PTT, inputs): a pill with the state text (e.g. TX / RX) and when it alarms;
- a tile in **alarm** turns pink with a red border and "ALARM: …".

The **Outputs** section has OUT1 (GPIO 4) and OUT2 (GPIO 5) with **ON** and **OFF** buttons. The state shown is the
one the NanoHam confirms (channels CH21 and CH22): "?" if no confirmation arrives. Outputs are off when the NanoHam
powers up.

The number of tiles per row is set in Settings ("Tiles per row").

---

## Charts page

![The Charts page](docs/img/en/02-grafici.png)

Each chart shows the **last minutes** of some channels. Choose how many at the top: 1, 5, 15, 30 or 60. Times are
UTC.

At first there is one chart per unit (kV, V, °C, A, states) with the active channels.

**Chart type**: the type buttons are at the top right of each chart; the chosen one is red.

| Type | When to use it |
|---|---|
| **Lines** | the usual one, for voltages and currents |
| **Steps** | the value holds until the next one: for states and values that change in steps |
| **Points** | to see every measurement, without joining them |
| **Area** | like Lines but filled: shows well how much a temperature rises |
| **Bars** | the period split into 40 columns, each the mean. For PTT and inputs it is the share of time ON |

**⚙ Settings** opens that chart's row in Settings and makes it blink.

Under each chart there is the legend. A channel without data is grey with "no data". Logic states of several
channels in the same chart are slightly offset so they do not hide each other.

---

## Settings page

The page is long: scroll with the mouse wheel.

### NanoHam

![Settings: NanoHam and link](docs/img/en/03-config-collegamento.png)

- **Name**: the NanoHam's name (e.g. 10GHz, 47GHz, Pippo). Up to 24 characters, no commas. It is also saved in the
  NanoHam, see [Name and serial number](#name-and-serial-number).
- **On**: untick to stop reading the NanoHam (state OFF).
- **Factory code**: the chip's serial number, read from the NanoHam.

### Link

One single place to choose how the NanoHam transmits and how the PC reads it.

| Choice | The NanoHam transmits | The PC reads |
|---|---|---|
| **Optical fiber** | on the fiber only, Wi-Fi off | the COM port |
| **Wi-Fi** | on Wi-Fi only; the fiber is silent but still takes commands | the network |
| **Fiber and Wi-Fi** | on both | the COM port; another PC can read it over Wi-Fi |

**Fiber**

- **COM port**: the list of ports. The recognised fiber cable is marked "fiber cable".
- **Connect**: opens the chosen port now. If the NanoHam was on "Wi-Fi only", the program switches to "Fiber and
  Wi-Fi" and tells the NanoHam over Wi-Fi, so the fiber talks again without losing the Wi-Fi.
- **Refresh**: reads the ports again (after plugging the cable).

The speed is fixed at 115200 baud: nothing to set.

When the PC reads the fiber, "Optical fiber" and "Fiber and Wi-Fi" take effect as soon as you click them: no need for "Save". "Wi-Fi" is confirmed with "Save and send to the NanoHam". While it reads the fiber, the program checks that the NanoHam has its Wi-Fi on or off as chosen here. If not, it tells the NanoHam by itself, over the fiber, within about ten seconds.

**Wi-Fi**

- **Network (SSID)** and **Find networks**: the NanoHam looks for the networks around it. The list shows the signal
  it receives (dBm, bars and a word: excellent, good, fair, weak, very weak), strongest on top, and whether the
  network is secured or open. One click picks it. 2.4 GHz networks only.
- **Password**: empty = keep the one already saved in the NanoHam. When the NanoHam already has a network, the field
  says so ("already saved: leave empty").
- **Network name**: letters, digits and "-", up to 24. The NanoHam then answers as `<name>.local`. With several
  NanoHams use different names (e.g. `nanoham-10g`, `nanoham-24g`).
- **IP address (optional)**: if the PC does not find `<name>.local`, type here the IP shown in the state line.

When the NanoHam is connected, the **Connected to «network»** box shows bars, dBm, signal quality, IP and network
name.

**Save and send to the NanoHam** saves everything on the PC and sends to the NanoHam only what changed (name, mode,
network, network name, password). If you change only the mode, network and password stay as saved. To switch to
"Wi-Fi" the first time, the NanoHam must be read over the fiber, because the change is sent from there.

**If the fiber stays silent.** With "Fiber and Wi-Fi" (and with "Optical fiber" too, when the NanoHam has a saved
network), when nothing comes from the fiber for 6 seconds the PC tries the Wi-Fi. If it finds the NanoHam there in a
different mode from the one chosen, it corrects it and goes back to the fiber. If the Wi-Fi is silent too, it stays
on the fiber with its alarms and tries again after 5 minutes.

### Channels

![Settings: channels](docs/img/en/04-config-canali.png)

One row per channel. **CH** is the number the NanoHam sends (line `CH<n>,<value>`).

| Field | What it does |
|---|---|
| CH | channel number |
| Name | name of the measurement (e.g. V Helix) |
| Type | **analog** (a number) or **logic** (a state: received ≥ 0.5 = ON) |
| Unit | kV, V, A, °C… |
| Ratio | shown value = received value × ratio + offset. With a 1:10 divider in front of the input, use 10 |
| Offset | added after the ratio |
| Decimals | digits after the point |
| Full scale | where the tile bar is full |
| Alarm below / above | thresholds; empty = off |
| NO DATA alarm | alarm if the channel sends nothing for more than 1 s |
| ON / OFF text | for logic channels (e.g. TX / RX) |
| Alarm if | for logic channels: alarm when the state is ON or OFF; empty = never |
| Tag | blue text on the tile (e.g. 15 bit) |
| Active | the channel is shown, logged and can go in charts |
| Colour | line colour in charts; "auto" = automatic |
| Remove | removes the channel |

Below the table:

- **Save**: saves the channels.
- **Add channel**: a new row.
- **NanoHam channels**: puts back the 14 standard NanoHam channels.
- **Tiles per row**: how many tiles on the Measurements page.
- **Alarm window**: when ticked, a new alarm also opens a window on top.

**Standard NanoHam channels**

| CH | Measurement | Input |
|---|---|---|
| 1 | V Helix (kV) | DFR1184 0x48, 0–10 V shown as 0–10 kV |
| 2 | V Master | Vread2, 0–24 V |
| 3 | V Slave | Vread3 (1:5 divider, ~16.5 V max) |
| 4 | V Aux | Vread4 (1:5 divider, ~16.5 V max) |
| 5 | T box | LM35 on A6 |
| 6 | T heatsink | LM35 on A7 |
| 7 | PTT (In 1) | logic input 1 |
| 8 | In 2 | logic input 2 |
| 9 | I A0 (ACS712) | current sensor |
| 10 | I INA219 | current from the INA219 (0x40) |
| 11–13 | ADC A/B | free inputs of the DFR1184 |
| 14 | V INA219 | voltage from the INA219 |
| 21–22 | OUT1 / OUT2 state | output confirmation (not shown as tiles) |

With Wi-Fi on, the LM35s (CH5 and CH6) may read badly: on the ESP32-S3 that ADC is shared with the Wi-Fi.

### Outputs

![Settings: outputs and charts](docs/img/en/05-config-uscite-grafici.png)

For OUT1 (GPIO 4) and OUT2 (GPIO 5): **Name**, **On text**, **Off text** and **Show** (the tile appears on the
Measurements page). **Save outputs** saves.

### Charts

One row per chart:

- **Title** and **Height** (pixels, 120–1200);
- **Type**: Lines, Steps, Points, Area or Bars (same as the buttons on the chart);
- **Remove**: removes the chart;
- the **channel boxes**: active channels only; those not sending data now say "no data".

**Save charts** saves, **Add chart** adds a row and scrolls to it, **Default charts** puts back one chart per unit.

### Language

Bottom left: **Italiano** or **English**. The program redraws at once.

---

## Log page

![The Log page](docs/img/en/06-log.png)

Writes the measurements to CSV files, which open in Excel or LibreOffice.

- **Log**: switches logging on and off.
- **Folder**: where the files go ("…" to choose it). Default: `Documents\NanoHam log`.
- **Every (s)**: one row every how many seconds (0.1 to 3600).
- **Save**, **Open folder**.

The files:

- one file per day (UTC): `nanoham_<name>_<YYYYMMDD>.csv`;
- ";" separator, decimal point;
- first column `UTC` (date and time), then **one column per active channel** ("Active" ticked) with the value already
  scaled (or the state text for logic channels), and at the end `Allarmi` with the alarms active at that moment;
- a channel without data has an empty cell.

To leave a channel out of the file, untick its "Active". Logging goes on with the window minimised or on another
page.

---

## Analysis page

![The Analysis page](docs/img/en/07-analisi.png)

Analyses the CSV files saved by the Log, many days together, to see how the station behaves over time. The program
does the maths on the PC: no internet, no keys.

**Opening files**

- **Open CSV files…**: choose one or more files (Ctrl or Shift to choose many).
- **All logs in a folder**: takes every CSV in a folder.

Files can be of different days and in any order. The program sorts them by time, and a row found in two files counts
once. Files saved again with an Italian Excel (decimal comma) are fine too.

**Chart of the whole period**

- **Channel**: choose what to see, or click a row of the table.
- The chart draws the minimum and maximum of each pixel, so even a short peak shows.
- **Transmissions** (PTT in TX) are shaded pink behind the trace.
- **Drag** with the mouse to zoom in; **double click** for the whole period again.
- Where data is missing the line breaks.

**Table per channel**: Min, Max, Mean, Standard deviation, **Trend per day** (with ⚠ when the channel really moves
over time), number of sudden **Jumps** and the share of time with **No data**. For logic channels: share of time ON
and number of times.

**Written summary** (right), with these parts:

![The summary](docs/img/en/08-analisi-riassunto.png)

- **Period**: from when to when, rows, files, interval between rows; **gaps in the data** (program closed, PC off,
  logging stopped) with the longest.
- **Measurements**: for each channel mean, minimum and maximum with date and time, the range holding 90% of the
  values, and the mean day by day.
- **States**: for PTT and inputs, time ON, how many times, mean and longest length.
- **Transmission**: from the PTT, number of transmissions, share of time in TX and length; for each measurement the
  value in TX and in RX; for **temperatures** how much they rise in each TX on average and at most.
- **Alarms**: which, for how long in all, first and last.
- **Worth a look**: the unusual things found:
  - a channel **slowly rising or falling** (drift), with how much per day;
  - **sudden jumps** (RF pickup, a loose contact or a real event), with the largest;
  - a channel **stuck** at the same value (input disconnected or faulty sensor?);
  - a channel **without data** in the whole period;
  - a measurement that **follows the transmission** (e.g. a voltage dropping in TX).

**Export summary…** saves the text to a `.txt` (or `.md`) file, to keep or to e-mail.

Speed: three days at one row every 5 seconds load in a couple of seconds. A month at one row per second takes about
half a minute.

---

## Alarms

A channel is in alarm when:

- it is below **Alarm below** or above **Alarm above**;
- it is a logic channel in the state chosen in **Alarm if**;
- it sends no data for more than 1 s and has **NO DATA alarm**.

What happens with a new alarm:

1. the tile turns pink with a red border;
2. the PC beeps;
3. the window title starts with **ALARM** and the list;
4. if **Alarm window** is ticked, a window opens on top (a new alarm is added to the one already open);
5. the log's "Allarmi" column records it.

**At start-up** and after **Connect** alarms stay quiet until the link has been in LINK for 5 seconds: no beeps and no
windows while the program connects. After that, if the link drops, NO DATA rings.

---

## Name and serial number

- The **factory code** comes from the NanoHam's ESP32 chip (12 hex digits, e.g. `A0A9D30AF6E8`). It never changes: it
  is the **serial number**. It is shown in the left column (S/N) and in Settings.
- The **name** is yours (e.g. 10GHz, 47GHz, Pippo). It is saved **in the NanoHam**, so you recognise it on any PC:
  when a PC reads it, it takes its name from there.

---

## USB serial monitor commands

The NanoHam can also be set from the Arduino IDE serial monitor, at 115200 baud, on the Nano ESP32's USB:

| Command | What it does |
|---|---|
| `WIFI` | shows the Wi-Fi state |
| `WIFI SSID <network>` | Wi-Fi network |
| `WIFI PASS <password>` | password |
| `WIFI NAME <name>` | network name (`<name>.local`) |
| `WIFI MODE FIBER` / `WIFI` / `BOTH` | fiber only / Wi-Fi only / both |
| `WIFI SCAN` | looks for nearby networks |
| `LABEL <name>` | NanoHam name |
| `OUT 1 1`, `OUT 1 0` | switches an output on / off |
| `CAL AUTO`, `CAL SHOW` … | guided channel calibration |

**Caution**: on the Nano ESP32, opening and closing the USB port with DTR on may leave the board in download mode (it
shows up as "USB JTAG/serial debug unit" on another COM port and does not measure). Press the reset button **once**.
For normal use, set the NanoHam from nanoHam Console over fiber or Wi-Fi.

The full protocol (lines `CH<n>,<value>`, `#WIFI`, `#ID`, `#SCAN`, commands) is in
`control-board/GigaMeasureDisplay/PROTOCOLLO.md`.

---

## Where settings are stored

- Settings: `%APPDATA%\nanoHamConsole\` (name, link, channels, outputs, charts, log, language).
- Program errors: `%APPDATA%\nanoHamConsole\error.log`.
- CSV logs: the folder chosen on the Log page (default `Documents\NanoHam log`).
- In the NanoHam: mode, network, password, network name and board name.

Uninstalling the program keeps settings and logs.

---

## Troubleshooting

| What you see | What to do |
|---|---|
| **NO PORT** at first start | plug the fiber cable, then Settings → Refresh → choose the port → Connect |
| **ERROR** on the COM port | another program uses the port (EMELab, a serial monitor, another nanoHam Console): close it |
| **NO DATA** on the fiber | is the NanoHam on? Fiber well seated in both modules? If the NanoHam is on "Wi-Fi only" the program fixes it by itself over Wi-Fi in about twenty seconds; otherwise choose "Fiber and Wi-Fi" and press Save and send |
| **ERROR "not reachable over Wi-Fi"** | wait a few seconds (the NanoHam is connecting or restarted); if it stays, type the IP in "IP address (optional)" and press Save and send |
| The NanoHam does not join the network | check network and password; the NanoHam sees 2.4 GHz networks only; use Find networks to see the signal (below −80 dBm is weak) |
| **Find networks** says "No answer" | the NanoHam firmware is old: update it |
| CH5 / CH6 odd with Wi-Fi on | the ADC is shared with the Wi-Fi: use "Optical fiber" when you need accurate temperatures |
| After a firmware update the NanoHam does not restart | it stayed in download mode: press reset once |
| The desktop icon is still the old one | install again; if it stays, Win+R → `ie4uinit.exe -show` → Enter |
| Windows blocks the setup | "More info" → "Run anyway" (the program is not signed) |
| Many discarded lines | dirty or over-bent fiber, unclean connectors, noise on the USB-serial cable |

---

## Quick reference

- Fiber: 115200 baud, 8N1. The FTDI cable is found by itself.
- Wi-Fi: TCP port 4000, `<name>.local`, one PC at a time reads over Wi-Fi.
- States: LINK OPTICAL, LINK OPTICAL + Wi-Fi, LINK Wi-Fi, NO DATA, ERROR, NO PORT, OFF.
- Charts: Lines, Steps, Points, Area, Bars; ⚙ Settings jumps to the chart's row.
- Log: one CSV per day in UTC, one column per active channel.
- Analysis: many CSV files at once, chart with zoom, table, exportable summary; all on the PC.

nanoHam Console · © Ivan De Cesaris IZ0JNY · GPL-3.0-or-later licence · <https://github.com/IZ0JNY/nanoHam>
