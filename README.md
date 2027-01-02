# Sensus CarPlay Core

A reusable embedded C library for extending Apple CarPlay on Volvo Sensus infotainment systems.

CarPlay Core provides a common integration layer for custom applications running on Windows CE-based Volvo head units, supporting fullscreen rendering, video processing, touch input and digital instrument cluster integration.

The library exposes a unified C interface while encapsulating platform-specific implementation details.

## Features

- Fullscreen CarPlay rendering at 748 × 856 pixels.
- Support for frame rates up to 60 FPS.
- Runtime detection of compatible CarPlay software builds.
- Hardware abstraction for multiple IHU generations.
- H.264 video stream processing.
- Touch input and optional multitouch gestures.
- CarPlay connection and display lifecycle management.
- Home screen tile integration.
- Experimental digital instrument cluster navigation.
- Cross-compilation and packaging tools.
- Emulator-based automated testing.

## Applications

CarPlay Core can be integrated into custom Sensus applications through its public C interface.

- [CarPlay Full](https://github.com/nis057489/Sensus_Fullscreen_Carplay) — A complete fullscreen CarPlay application.
- [Example application](example/) — A minimal reference implementation demonstrating library integration.

If you are a Volvo owner looking for a ready-to-use application, start with CarPlay Full.

> [!CAUTION]
> This is experimental third-party software. Installing unofficial software can permanently damage your vehicle's infotainment system. The software is provided without warranty.
>
> Recent changes have been validated on a PC but have not necessarily been tested on physical head units. Installation and testing must be performed while safely parked.

## Architecture

CarPlay Core extends the vehicle's existing CarPlay subsystem without replacing its firmware or implementing the CarPlay protocol independently.

```mermaid
flowchart TD
    A[iPhone] <-->|CarPlay| B[Existing Sensus CarPlay subsystem]

    subgraph Core[CarPlay Core]
        C[Runtime compatibility detection]
        D[Session and display management]
        E[Video stream processing]
        F[Touch input]
        G[Platform abstraction]
    end

    B <--> D
    B --> E
    F --> B
    C --> D
    G --> D
    G --> E

    D <--> H[Public C API]
    E --> H
    H <--> I[Host application]
    I --> J[Centre display]
    E --> K[Digital instrument cluster]
```

The library separates hardware-specific behaviour from application logic, allowing applications to share a common CarPlay integration layer.

### Repository structure

| Directory | Purpose |
|---|---|
| `core/` | CarPlay integration, state management and public API |
| `h264/` | H.264 video processing components |
| `example/` | Reference application |
| `ihu/` | Platform SDK and application packaging tools |
| `tests/` | Automated tests and test infrastructure |
| `third_party/` | Third-party dependencies |
| `tools/` | Development utilities |
| `docs/` | Technical documentation |
| `.github/` | Continuous integration workflows |

### Technical documentation

- [Public C API](core/carplay_core.h)
- [Implementation and reverse-engineering notes](docs/how-it-works.md)
- [Wireless adapters and their quirks](docs/adapters.md)
- [Testing infrastructure](docs/testing.md)
- [Engineering and contribution guidelines](AGENTS.md)

## Platform compatibility

| Capability | IHU 3.2 | IHU 3.0 |
|---|---|---|
| Fullscreen rendering | Supported | Supported |
| Touch input | Supported | Supported |
| Multitouch | Supported | Vehicle validation pending |
| Display recovery after interruptions | Supported | Experimental |
| Home screen tile | Supported | Not supported |
| Instrument cluster navigation | Experimental | PC-tested only |
| Physical vehicle validation | 2019 XC40 | Pending for current implementation |

Community reports also indicate compatibility with certain IHU 3.1 systems, although their software build identifiers have not yet been confirmed.

### Supported software builds

Compatibility is determined at runtime using the vehicle's existing `DiPO.exe` implementation.

| Build identifier | Platform |
|---|---|
| `4971FD1F` | IHU 3.2 |
| `0F5D5C05` | IHU 3.2 |
| `D9E75D0D` | IHU 3.0 |
| `08B3C81F` | IHU 3.0 |

Of these builds, `4971FD1F` has been validated on a physical vehicle using this implementation.

Unrecognised builds are reported without applying runtime modifications.

## Design principles

### Compatibility-first integration

Platform-specific behaviour is isolated behind common interfaces, and runtime modifications are conditional on recognised software builds.

### Performance

The library is designed for a resource-constrained embedded environment, with particular attention to:

- Video decoding and rendering overhead.
- Memory copying.
- Frame scheduling.
- Display latency.
- Efficient state transitions.

The requested frame rate is configurable up to 60 FPS. Actual performance depends on the connected device and head unit.

### Reversible runtime behaviour

Runtime changes are applied in memory rather than by modifying the original firmware.

Restarting the head unit restores the original CarPlay display configuration. Recovery logic also avoids repeating certain modifications following an unsuccessful application startup.

### Application independence

The public API allows multiple applications to be developed against a common implementation.

Exclusive ownership prevents competing CarPlay Core applications from managing the same session simultaneously.

## Building from source

### Requirements

- Python 3.9 or newer
- Git
- Zig toolchain
- Pillow

Clone the repository:

```bash
git clone https://github.com/nis057489/Sensus-CarPlay-Core.git
cd Sensus-CarPlay-Core
```

Install the build dependencies:

```bash
pip install ziglang pillow
```

### Build the example application

```bash
python build.py usb AA
```

The generated package is available at:

```
build/usb/CarPlayE_v0.1.0.vbf
```

The two-letter identifier specifies the installation package version. Use a higher identifier for subsequent installations.

The default part number is `31667039`. An alternative can be supplied when required:

```bash
python build.py usb AA 32218469
```

### Installation

Before installing the example, remove other fullscreen CarPlay applications, including Lysview.

Install the generated package using the appropriate Sensus installation procedure, restart the head unit with the iPhone disconnected, then launch the application before connecting the phone.

## Developing an application

CarPlay Core can be included as a Git submodule or maintained alongside your application repository.

### 1. Create an application

Use the reference application in `example/` as a starting point.

Copy the following application components:

```
MyApp/
├── app.conf
├── icon.png
└── qml/
```

Additional example source files can be copied if a custom native window implementation is required.

### 2. Configure the application

Update `app.conf` with unique application identifiers:

- Application name
- `ViewProcess`
- `PackageID`

### 3. Implement the interface

Custom interfaces must remain compatible with the head unit's Qt 5.1 environment and QtQuick 2.0.

The reference application provides an example of integration between the native C interface and QML.

### 4. Build the application

```bash
python path/to/Sensus-CarPlay-Core/build.py \
    --app path/to/MyApp usb AA
```

## API overview

The public interface is defined in
[`core/carplay_core.h`](core/carplay_core.h).

| API | Responsibility |
|---|---|
| `core_start()` | Initialise core services and logging |
| `carplay_start()` | Initialise CarPlay integration |
| `carplay_rejoin()` | Request CarPlay reconnection behaviour |
| `screen_start()` | Initialise screen rendering |
| `screen_draw()` | Render the current video frame |
| `carplay_show()` | Control CarPlay visibility |
| `carplay_place()` | Configure the rendering region |
| `carplay_press()` | Handle touch input |
| `carplay_end()` | Release the session and restore display configuration |
| `dim_map()` | Configure instrument cluster navigation |
| `carplay_under()` | Configure IHU 3.0 rendering behaviour. Call it before `carplay_start()`, and again when the page is loaded |

Applications can monitor the following state variables:

- `carplay_link` — Connection and compatibility status.
- `carplay_size` — Current display configuration.
- `carplay_live` — CarPlay activity state.

For a working integration, refer to the
[example application](example/) and the public header.

### Integration considerations

- A CarPlay connection retains its negotiated resolution until reconnection.
- Competing applications receive `LINK_RIVAL` when another application owns the session.
- Video callbacks execute on the decoder thread and should signal the application rather than directly perform GUI operations.
- Applications must release the CarPlay session when shutting down.
- IHU 3.0 uses a different rendering mechanism and requires a transparent application region where the underlying video is displayed.

Applications targeting IHU 3.0 should follow the reference implementation's `under` property and rendering behaviour.

Application developers are responsible for ensuring that their interfaces are appropriate for use in a vehicle and comply with applicable requirements.

## Testing

CarPlay Core supports automated testing of the compiled ARM implementation using emulated hardware and software interfaces.

The test environment substitutes the relevant head unit and iPhone interactions, allowing core behaviour to be exercised without requiring a physical vehicle.

### Run the tests

```bash
pip install PySide6 "unicorn>=2"

python build.py
python build.py --fake30
python tests/test_unit.py
```

The test infrastructure uses the compiled target implementation rather than a separate reimplementation of the core logic.

For further information, see the
[testing documentation](docs/testing.md).

Emulator-based testing complements, but does not replace, validation on physical hardware.

## Contributing

Contributions that improve compatibility, performance and correctness are welcome.

Please review the [engineering guidelines](AGENTS.md) before submitting changes.

### Contribution requirements

- Maintain compatibility with existing applications.
- Avoid regressions in rendering performance.
- Provide appropriate automated tests.
- Document hardware-specific assumptions.
- Clearly distinguish emulator validation from physical vehicle validation.
- Open a draft pull request for changes requiring further vehicle testing.
- Obtain validation on IHU 3.0 and IHU 3.2 before merging changes, subject to the exceptions documented in the engineering guidelines.

For proposed changes identified through code inspection or AI-assisted analysis, open an issue before submitting a pull request.

### Current development priorities

- Additional IHU 3.0 vehicle validation.
- Reliable display restoration following reversing camera interruptions.
- Identification of additional compatible CarPlay software builds.
- Improved video throughput and rendering performance.
- Interactive home screen tile support.
- Improved behaviour following software updates.

### Compatibility reports

When reporting an unsupported head unit, include:

- Vehicle model and year.
- IHU version.
- CarPlay software identifier reported by the example application.
- Relevant diagnostic information.

Review diagnostic logs for personal information before publishing them.

Do not upload proprietary vehicle firmware or executable files.

## Acknowledgements

CarPlay Core builds upon the reverse-engineering and software development work of the Volvo Sensus community.

- **Zephyre195** — Lysview, foundational CarPlay integration, video stream access, touch input and instrument cluster navigation.
- **aaayd** — SPAppstore, SensusAuto, SensusMirror, video decoding, rendering, application windows and logging.
- **Salru13 and KxP** — Android Auto+ and IHU 3.0 video processing.
- **mazzarin** — IHU 3.0 integration, Mjolnir and Stormbreaker, rendering, touch input and software compatibility.
- **kaamo5** — IHU 3.0 software compatibility and display session behaviour.
- **zengchao0215** — Additional IHU 3.2 software compatibility.
- **sls13n** — Sensus interface research and video decoder configuration.
- **OpenIHU contributors** — Embedded application development infrastructure.
- **FFmpeg contributors** — H.264 video decoding.
- **nis057489** — High-frame-rate rendering, event-driven redraw, memory-copy optimisation, home screen integration and the shared core architecture.

This repository continues the development history of Lysview.

AI-assisted development was used extensively throughout the project.

## Licence

CarPlay Core contains components distributed under multiple licences.

| Component | Licence |
|---|---|
| `core/`, `example/`, `tests/` | GPL-2.0 |
| FFmpeg H.264 decoder | LGPL-2.1-or-later |
| `ihu/` build tools | PolyForm Noncommercial 1.0.0 |
| `ihu/openihu/` | MIT |

Applications incorporating the core must comply with its GPL-2.0 licensing requirements.

The noncommercial build tools are subject to separate restrictions.

See [LICENSE](LICENSE) and [NOTICE.txt](NOTICE.txt) for details.

## Disclaimer

Sensus CarPlay Core is an independent community project and is not affiliated with, endorsed by or supported by Volvo Cars or Apple.

The repository does not distribute proprietary vehicle firmware or Apple's CarPlay implementation.
