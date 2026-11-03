# x0x

808 and 909 kick machines for Digitakt and Digitone.
Select a model, shape the kick, and use your device's normal sequencer, filters,
AMP controls and effects.

## Supported devices

| Device | Required OS |
| --- | --- |
| Digitakt mk1 | 1.54 |
| Digitone mk1 | 1.44 |

Use the build for your exact device and OS. Digitakt II and Digitone II are not supported.

## Install

There are no published release downloads yet. Follow the
[build instructions](docs/development.md#build-and-test) to create your firmware
image from your own stock OS download. The resulting files are:

| Device | Firmware image |
| --- | --- |
| Digitakt mk1 | `out/dt/x0x.syx` |
| Digitone mk1 | `out/dn/x0x.syx` |

Back up your projects and sounds. Follow your device's OS-upgrade procedure,
send the matching image with Elektron Transfer or `elektroid-cli`, and confirm
the upgrade on the device. Wait for the upgrade and restart to finish.

## Play your first kick

1. Select the track you want to use.
2. Open its machine selector and choose **X0X KICKS**. On Digitakt, use
   **FUNC + SRC**. On Digitone mk1, hold
   the track key, open **MACHINES**, then select X0X.
3. Open **SRC** on Digitakt, or **SYN2** on Digitone mk1.
4. Set **MODEL** to **0** for 808 or **127** for 909, then trigger a note or
   place a trig in the sequencer.
5. Adjust the controls below. Changes take effect on the next hit.

| Knob | Label | What it does |
| --- | --- | --- |
| A | TONE / TUNE | 808: Tone, from darker to brighter. 909: Tune, shaping the pitch sweep. |
| B | DECAY | Adjusts the kick's decay. |
| C | ATTK | Shapes the 909 attack. Hidden for 808. |
| F | MODEL | Selects 808 at values below 64 and 909 at 64 or above; its graphic shows 808 or 909. |

Tone/Tune, Decay and Attack start at 64. Use the native AMP/track volume for
level. AMP envelopes and note length can shorten the sound; check those settings
if a long kick gets cut off.

## Current limitations

- Older Digitakt/Digitone sounds saved with an earlier X0X build, including
  builds before the SDK alpha port, must have X0X selected again and be saved. There is no automatic migration.
- Broader sound-fidelity acceptance and physical Digitakt/Digitone qualification
  remain in progress. See [current qualification](https://github.com/simonjohansson/x0x/issues/94)
  for tested builds and workloads.

For development, model research and test commands, see the
[development guide](docs/development.md).
