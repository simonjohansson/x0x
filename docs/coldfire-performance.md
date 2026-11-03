# ColdFire optimization evidence

## Current result — 2026-11-03

The local `sdk-alpha-port` build labelled `X0XR` stayed below 100% measured DSP
load on Digitakt mk1 OS 1.54 with FAST AUDIO off, using one X0X track. The
highest sampled block was 97.40% for the 808 and 99.50% for the 909. This is a
bounded result for the tested project and controls; the 909 has little remaining
headroom. It does not establish glitch-free audio for every project.

The diagnostic image includes DigiHealth 1.2, built through its upstream build
script at revision `367448a`, and clean SDK revision `934ad44`. The installed
version and reset helper uptime were verified. Normal `firmware:dt` and
`firmware:dn` builds retain the `X0X2` label and do not include DigiHealth.
Digitone packaging passes; Digitone has not been installed or timed here.

## Implementation and sound

Both engines use Clenshaw summation: the 808 uses two interpolated carrier
lookups instead of six per sample, and the 909 uses two instead of ten.
Envelopes still update every sample. Frozen coefficients, phase evolution and
the existing post-engine gain are unchanged. Finite sine-table interpolation
means the new carrier arithmetic is not bit-identical to the pre-Clenshaw
engines. Maximum sample changes in the complete-hit comparison are
`2.7418136596679688e-6` (808) and `1.6391277313232422e-7` (909) DSP full scale.

The subsequent scheduling changes produce exactly the same samples as the
saved first Clenshaw build, `X0XC`, for six complete 808 hits and ten complete
909 hits, including control corners and fractional controls:

- The 808 prepares its 300 control-dependent coefficients over the first six
  callbacks, fifty per callback. It avoids unused cubic work at one-sample
  onset knots and caches envelope metadata within each callback.
- The 909 reuses onset dot products and prepares the next interval's fifteen
  amplitude channels (harmonics 1–7) over three callbacks, in groups of 3/6/6. Full cache
  preparation remains as a fallback.
- Independent 808 amplitude, carrier interpolation and Tone-filter products
  use separate EMAC accumulators. The fade coordinate advances by exact integer
  addition within each block.

Independent integer specifications mirror the changed arithmetic and private
state. The 808 stack frame grows from 128 to 256 bytes; diagnostic stack guards
grow accordingly. Each engine still uses a 352-word payload inside the existing
1,412-byte tagged voice allocation. These optimizations change no model
coefficients, public SDK interfaces or saved controls.

## Component qualification

- Nine focused ColdFire tests pass: integer output and state agreement, frozen
  waveforms, independent slots, invalid controls, latching and ABI/EMAC guards.
- `mise run test` passes 86 host tests without skips, plus the media controller
  and C control boundary checks. The obsolete test for the removed DN2 native
  frame hook was removed; independent SHARC research checks remain.
- 808 recorded-source qualification passes 22 selected cases. Maximum error
  against the frozen DSP-scale waveform is `2.663027948809904e-6` full scale;
  maximum relative L2 error is `7.104779207589222e-5`.
- 909 qualification passes 731 renders, including 721 held-out settings / 724
  source events. Maximum frozen-waveform error is `1.1444710032726402e-6`
  full scale. Median error against the recordings is 2.5298113% L2.
- The existing `1e-5` full-scale port-error gates were not relaxed. These are
  development/fitting-cohort comparisons, not fresh-source listening acceptance.
- A separate conservative envelope-hull calculation bounds Clenshaw states at
  9.945 versus the 808 limit of 32, and 1.338 versus the 909 limit of 8. Checked
  integer renders report no overflow.

The final local 808 receipt is
`out/clenshaw/qualification-808-X0XR-final/report.json`; the 909 receipt is
`out/909-model/qualification/coldfire/report.json`. Source, model, integer
reference and image identities were checked against current files. The 909
receipt also verifies rendered WAV and plot hashes through
`x0x.qualify909.load_report`. Both normal firmware receipts in
`out/{dt,dn}/build.json` match current source inputs and firmware hashes.

Documented entry points:

```sh
mise run test
mise run research:808:coldfire-model
mise run research:909:coldfire-model
mise run firmware:dt
mise run firmware:dn
```

The final 808 run used a separate destination to preserve earlier evidence:

```sh
mise run python -- -c 'from x0x import coldfire_field808 as c; c.qualify(c.cpu.ROOT / "out/clenshaw/qualification-808-X0XR-final")'
```

Private recordings are required for source qualification. See
[development setup](development.md) for dependencies and evidence boundaries.

## Estimated engine work

The local `out/clenshaw/compare.py` builds saved pre-Clenshaw engines alongside
current engines without editing tracked sources. It executes complete hits
through retirement at six 808 and ten 909 settings, covering START, interval
boundaries, body and tail. Every render has zero timing-decoder mismatches.

| Engine | Steady body before / after | Maximum complete-hit block before / after |
| --- | --- | --- |
| 808 | 24,308 / 13,685 estimated cycles | 30,489 / 19,223 |
| 909 | 17,110 / 11,997 estimated cycles | 29,491 / 17,923 |

808 START falls from 29,479–29,653 to 9,174–9,355 estimated cycles; 909 START
falls from 10,611–10,852 to 8,498–8,740. Counts include the diagnostic wrapper.
These are zero-wait core estimates, not physical handler cycles or total DSP
utilization. They exclude memory/cache contention and cannot establish a
concurrent-track budget. Source and image hashes bind the final comparison in
`out/clenshaw/work-comparison.json`.

## Physical Digitakt measurements

Exactly one X0X instance was verified on track 1, with stock machine IDs on
the other seven tracks. Both FAST AUDIO settings were verified from STATS,
with `fast_fault=false` and no heap faults. These figures are total DSP load
for the worst sampled 32-sample block, approximately 0.67 ms, rather than the
average load over a hit or the isolated engine cost.

| Engine / condition | FAST AUDIO on | FAST AUDIO off |
| --- | --- | --- |
| 808, single hits | 90.50% | 96.77% |
| 808, 8/16 Hz retriggers | 87.74% | 97.40% |
| 909, single hits | 91.38% | 99.11% |
| 909, 8/16 Hz retriggers | 90.92% | 99.50% |

Single-hit tests cover all control corners and midpoint settings. FAST-on
tests sample onset/body for 1.35 seconds per hit. FAST-off tests cover complete
hits through retirement: 5.7 seconds per 808 and 2.3 seconds per 909. Retrigger
tests use maximum Tone/Tune and Decay, with 909 Attack at zero; FAST-off tests
run for 3.2 seconds at each rate. Retired ages and restored controls were read
back. These differing test lengths are recorded in the receipts.

An additional FAST-off batch simultaneously retriggered the existing stock
tracks at 8 Hz, then added the X0X track:

| Workload | Measured peak |
| --- | --- |
| Seven stock tracks only | 86.73% |
| 808 plus seven stock tracks | 96.89% |
| 909 plus seven stock tracks | 98.96% |

All seven stock note routes and active AMP phases were observed. Six stock
tracks had nonzero samples in the sampled output blocks; one did not. This
checks the existing kit, not seven independently qualified audible sample
voices or arbitrary FX settings. Each combined workload ran for 6.2 seconds.

Local build provenance, installed identity, screenshots and strict JSON
receipts are retained under `out/clenshaw/device-X0XR/`:
`build.json`, `installed-version.txt`, `fast-report.json`,
`nonfast-report.json`, `kit-report.json` and `final-state.json`. Workload drivers
are retained in the parent `out/clenshaw/` directory and hashed in the receipts.
The firmware hash is
`c646d7489b40de8e573ce556ce317ec9ba18b1419fb7ac2b6aa275ac9b476ebc`.
No project or sample saves were performed. Original controls were restored;
the final state has FAST AUDIO off. DigiHealth normally enables FAST AUDIO
again after reboot. No audio recording or listening acceptance is claimed.

## Historical measurements

Earlier labelled images are superseded by `X0XR`; their raw receipts remain
available locally. They are not qualification of the current source.

| Historical build | 808 highest FAST-off peak | 909 highest FAST-off peak |
| --- | --- | --- |
| `X0XC`, initial Clenshaw only | 117.22% | 104.11% |
| `X0XQ`, before the final 808 carrier/filter changes | 100.38% | 99.32% |

`X0XC` evidence is in `out/clenshaw/device/`, and `X0XQ` evidence is in
`out/clenshaw/device-X0XQ/`. Intermediate `X0XN` and `X0XP` receipts and failed
or interrupted development logs are also preserved. Earlier FAST-on `X0XQ`
peaks were 90.37% for the 808 and 91.36% for the 909; the current same-build
comparison is above.
