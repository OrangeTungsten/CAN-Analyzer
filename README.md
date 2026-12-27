# IntelliGauge CAN Analyzer

A Python-based CAN bus log analyzer for inspecting CAN frames, identifying message patterns, calculating message transmission frequency, and supporting CAN signal reverse engineering.

Its purpose is to help investigate vehicle CAN communication, recognize
message behavior, and support the process of identifying signals that
may later be used by other hardware.

Developed as a supporting software utility within the **IntelliGauge** project.

------------------------------------------------------------------------


## Features

-   Import CAN log files in `.log` and `.txt` formats.
-   Parse standard (11-bit) and extended (29-bit) CAN identifiers.
-   Support log entries with or without timestamps.
-   Group received messages by CAN ID and frame type.
-   Display the number of messages recorded for each CAN ID.
-   Show the DLC and detect how many data bytes change within each CAN
    ID group.
-   Calculate the average message frequency in Hz when timestamps are
    available.
-   Display the timestamp and individual data bytes for each message.
-   Report invalid or unsupported log lines during import.

## User interface

The application contains two main data views:

### CAN ID overview

The main table groups messages by CAN ID and displays:

  -----------------------------------------------------------------------
  Column                              Description
  ----------------------------------- -----------------------------------
  CAN ID                              CAN identifier in hexadecimal
                                      format

  Frame Type                          Standard (`STD`) or extended
                                      (`EXT`) frame

  Messages                            Number of messages recorded for
                                      this CAN ID

  DLC                                 Data length code value(s) found in
                                      the group

  Changing Bytes                      Number of byte positions whose
                                      values vary within the group

  Last Timestamp (ms)                 Latest available timestamp for the
                                      CAN ID

  Frequency (Hz)                      Average message frequency
                                      calculated from available
                                      timestamps
  -----------------------------------------------------------------------

### Message inspector

Select a CAN ID in the overview table to inspect its individual
messages. The detail table displays the timestamp (when available) and
the eight CAN data-byte columns.

## Supported log format

The analyzer accepts entries in the following format:

``` text
[62439 ms] ID: 0x348 STD  DLC: 8 DATA: 00 2F 47 42 A1 35 00 40
```

The timestamp is optional. Entries without timestamps are also
supported:

``` text
ID: 0x348 STD  DLC: 8 DATA: 00 2F 47 42 A1 35 00 40
```

Each entry contains:

-   Optional timestamp in milliseconds, enclosed in square brackets.
-   CAN identifier in hexadecimal.
-   Frame type: `STD` or `EXT`.
-   DLC (data length code).
-   CAN data bytes in hexadecimal.

The current parser supports classic CAN payloads of up to 8 data bytes.
Lines that do not match the supported format, or contain invalid CAN
identifiers or payload lengths, are skipped and reported.

## Frequency calculation

When timestamps are present, the analyzer calculates the average message
frequency for each CAN ID group:

\[ f = `\frac{N-1}{(t_{\mathrm{last}}-t_{\mathrm{first}})/1000}`{=tex}
\]

Where:

-   \(f\) is the average frequency in Hz.
-   \(N\) is the number of timestamped messages in the group.
-   (t\_{`\mathrm{first}`{=tex}}) is the first timestamp in
    milliseconds.
-   (t\_{`\mathrm{last}`{=tex}}) is the last timestamp in milliseconds.

At least two timestamped messages with a positive elapsed time are
required. If timestamps are missing or insufficient, the frequency is
shown as `N/A`.

**Note:** The calculated frequency is an average over the recorded
interval. It does not describe short-term timing variations or jitter.

## Requirements

-   Python 3
-   PySide6

## Installation

Clone the repository:

``` bash
git clone https://github.com/YOUR_USERNAME/intelligauge-can-analyzer.git
cd intelligauge-can-analyzer
```

Create and activate a virtual environment (Windows):

``` powershell
python -m venv .venv
.venv\Scripts\activate
```

Install the dependency:

``` bash
python -m pip install --upgrade pip
pip install PySide6
```

## Running the application

Run the application from the project directory:

``` bash
python main.py
```

Click **Open CAN Log** and select a supported `.log` or `.txt` file.


## Current limitations

-   The application analyzes recorded log files; live CAN acquisition is
    not currently implemented.
-   The parser currently supports classic CAN frames with a maximum
    payload length of 8 bytes.
-   Frequency calculation requires millisecond timestamps in the log.
-   Frequency is calculated as an average across the available timestamp
    range.
-   Automatic signal decoding, DBC import/export, and signal database
    management are not currently included.


## Project context

IntelliGauge CAN Analyzer is a supporting development tool created as
part of the **IntelliGauge** project.



## Author

**Avram Kovačević**

Creator IntelliGauge project.

## License

GNU GENERAL PUBLIC LICENSE

------------------------------------------------------------------------

