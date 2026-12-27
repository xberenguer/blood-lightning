# Blood Lightning · Debug keyboard sync

**Why can the keys stay lit after the flash fades on screen?** The sky, bolt and keyboard have separate brightness curves. The [weather test](../src/weather_tests.blood#L80-L93) looks for ticks during the fade where `sky` and `bolt` are both zero but `keys` is still positive. At `start + duration`, all three must be zero.

## Check the clock

The [six-stage test](../src/phase_tests.blood#L16-L39) selects profile 779 and calls [`event_cue`](../src/weather.blood#L110-L134) at specific offsets from the start of the flash. Each tick represents [1/60 of a second](../src/assets.blood#L8).

| Ticks into the flash | What to look for |
| ---: | --- |
| 30 | Stage 5. The sky is at 201, the bolt at 252 and the keys at 255. |
| 34 | Stage 6 begins. |
| 72 | The flash is over. The cue returns to stage 0. |

[`play`](../src/window.blood#L89-L119) computes the tick from elapsed time. If a late frame takes you from tick 30 to 34, the picture and keyboard both get the stage 6 sample. The [timing checks](../FIDELITY.md#reference-checks) compare commands. The physical screen and keys can respond at different times.

## Follow the keyboard command

- **No keyboard activity.** Only [`wallpaper` mode](../src/main.blood#L36-L65) enables the keyboard. The [preview test](../src/renderer_tests.blood#L102-L110) sends 255 to `sync` and checks that the stored level stays at zero. If [`keyboard`](../src/keyboard.blood#L40-L54) cannot read the LED settings or open the system bus, wallpaper mode plays the sky alone.
- **Fewer writes than frames.** [`level` and `sync`](../src/keyboard.blood#L56-L67) round to the device range and skip repeated levels. With a maximum of 100, commands 181 and 182 both give 71.
- **Light after exit.** [Cleanup](../src/window.blood#L80-L83) attempts to [restore the starting brightness](../src/keyboard.blood#L69-L78), even after a failed write. A forced kill bypasses cleanup.

## Test restoration with a simulated LED

Follow [Build and run](../README.md#build-and-run) through `python build.py --verify`. The [integration test](../tools/integration.py#L90-L98) needs the resulting executable for its release preview. With Sway, dbus-daemon and PyGObject installed, run `python tools/integration.py` from the project root.

The [test setup](../tools/integration.py#L21-L47) uses a private Wayland display and sets the simulated LED to **73**. When the [second request fails](../tools/integration.py#L75-L83), the test expects [exit code 1 and a final request for 73](../tools/integration.py#L128-L155). For the separate M4 Air measurements, see [device behavior](../README.md#what-the-tests-cover).
