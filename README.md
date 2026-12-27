# Blood Lightning

**Flashing light** · [Preview](#preview) · [Visual guide](#how-the-storm-was-made) · [Gallery](#the-storm-gallery) · [Blood code](#read-one-flash-in-blood) · [Size](#what-fits-in-407-kb) · [Build](#build-and-run) · [Tests](#what-the-tests-cover)

An ASCII live wallpaper for Linux desktops with Wayland layer shell, written in **[Blood](https://blood-lang.org/)**. Clouds drift left across 121,856 fixed characters. The lightning and the keyboard backlight share one clock.

![Blood Lightning. A 12-second loop of three consecutive strikes and a synchronized keyboard on a MacBook Air.](docs/hero.webp)

Tested on a **13-inch M4 MacBook Air running Omarchy** with Hyprland on ARM64 Linux. [Wayland requirements and setup](#build-and-run) · [Debug keyboard sync](docs/engineering.md)

## Preview

| Quiet · 0 ms | Peak · 217 ms |
| --- | --- |
| [![Unlit clouds](docs/quiet.png)](docs/quiet.png) | [![Peak light across the same 512 × 238 grid](docs/peak.png)](docs/peak.png) |

Both PNGs are 2560 × 1664. Open either image to zoom in on individual characters.

**One flash in motion**

![The first flash of seed 340 at its native pace](docs/flash.webp)

The first flash of seed 340 lasts 50 ticks at 60 Hz, about 833 ms. The four-second preview eases back to its opening frame after the light fades.

### The keyboard follows the sky

![Illustration of the single keyboard backlight following three flashes](docs/keys.webp)

One brightness value controls the whole keyboard. The banner and close-up follow the same 12 seconds of one storm (seed 8780). Flashes 54–56 peak at 1.15, 4.65 and 9.58 seconds. Both previews keep Blood’s timing and brightness. The sky blends back to the start during the quiet final second. The wallpaper picks a new starting seed each time it runs.

## How the storm was made

### One bolt, three different skies

The left picture is a frame from the previous photo-based wallpaper. Follow the tip of the bolt. The middle and right pictures show Blood drawing that same shape in two new skies. In both versions the tip has moved to the right and the bends have changed.

| Original · photo-based | Generated A | Generated B |
| --- | --- | --- |
| [![Original strike](docs/source-2035.webp)](docs/source-2035.webp) | [![First procedural version](docs/sky-340-peak.webp)](docs/sky-340-peak.webp) | [![Second procedural version](docs/sky-9271-peak.webp)](docs/sky-9271-peak.webp) |
| [Before the flash](docs/source-2018.webp) | [Before the flash](docs/sky-340-quiet.webp) | [Before the flash](docs/sky-9271-quiet.webp) |

**[Open the interactive guide](https://xberenguer.github.io/blood-lightning/#making)** to switch all three pictures between dark and lit, compare the outlines, generate clouds and move through a flash one frame at a time. To use it offline, extract the project and open `docs/index.html` in a browser.

### What does Blood actually keep?

The original wallpaper stored each bolt on a 512 × 238 grid and its glow on a second grid. At one byte per cell, that’s **121,856 bytes** per map and **243,712 bytes** for both.

Blood [traces the bends](tools/fit_bolts.py) and stores **six bytes per point**. Four give its position, one gives its brightness and one gives its width. Blood uses these points to redraw the bolt and light the surrounding clouds.

The comparison uses **uncompressed pattern data**. Each close-up shows part of the original bolt map. The totals exclude image files and the memory needed to draw a frame.

**[Compare every visible bolt](https://xberenguer.github.io/blood-lightning/Traces.html#005)** · Browse all 294 bolts. Pattern 014 has six stages, bringing the total to 299 drawings.

**[005](https://xberenguer.github.io/blood-lightning/Traces.html#005)**　This is the bolt from the three skies above. Follow its long path to the two small forks.

<picture>
  <source media="(max-width: 700px)" srcset="docs/bolt-005-small.png">
  <img src="docs/bolt-005.png" alt="Bolt 005. A long hooked bolt with two small forks. The original close-up shows 100 × 60 cells (6,000 bytes). Blood stores 42 points on 3 paths. The third panel shows the result with random movement off. The original bolt and glow maps use 243,712 bytes. The points use 252 bytes and the remaining data uses 948 bytes. That gives 1,200 bytes in all, 99.51% less data.">
</picture>

**[372](https://xberenguer.github.io/blood-lightning/Traces.html#372)**　Look just left of the highest bend. Blood keeps the short branch and the light below it on separate paths, preserving the gap.

<picture>
  <source media="(max-width: 700px)" srcset="docs/bolt-372-small.png">
  <img src="docs/bolt-372.png" alt="Bolt 372. An arch with a gap on the left and two separate branches below. The original close-up shows 205 × 107 cells (21,935 bytes). Blood stores 171 points on 4 paths. The third panel shows the result with random movement off. The original bolt and glow maps use 243,712 bytes. The points use 1,026 bytes and the remaining data uses 950 bytes. That gives 1,976 bytes in all, 99.19% less data.">
</picture>

**[086](https://xberenguer.github.io/blood-lightning/Traces.html#086)**　Follow the fork down from the middle. Its fine branches account for many of the 26 paths in this bolt.

<picture>
  <source media="(max-width: 700px)" srcset="docs/bolt-086-small.png">
  <img src="docs/bolt-086.png" alt="Bolt 086. A branching bolt with a long downward fork. The original close-up shows 481 × 238 cells (114,478 bytes). Blood stores 419 points on 26 paths. The third panel shows the result with random movement off. The original bolt and glow maps use 243,712 bytes. The points use 2,514 bytes and the remaining data uses 994 bytes. That gives 3,508 bytes in all, 98.56% less data.">
</picture>

### What gets lost?

With random movement off, we can lay each redraw over its original. A cell counts as bright when its brightness is above **90 out of 255**.

**White** marks cells that are bright in both versions. **Orange** marks cells bright only in the original. **Blue** marks cells bright only in the redraw. The overlap score divides the shared count by the average of the two bright-cell counts.

**[005](https://xberenguer.github.io/blood-lightning/Traces.html#005)**　Both versions have 188 bright cells, but only 166 line up. The redraw misses the detached five-cell spark at the upper left and smooths the hook at the tip.

<picture>
  <source media="(max-width: 700px)" srcset="docs/overlap-005-small.png">
  <img src="docs/overlap-005.png" alt="Bolt 005. 88.3% overlap. The original has 188 bright cells and the redraw has 188. 166 are bright in both, 22 only in the original and 22 only in the redraw.">
</picture>

**[372](https://xberenguer.github.io/blood-lightning/Traces.html#372)**　Follow the short branch hanging from the arch. Its center stays white. The orange cells along its edges show where the original was wider.

<picture>
  <source media="(max-width: 700px)" srcset="docs/overlap-372-small.png">
  <img src="docs/overlap-372.png" alt="Bolt 372. 79.3% overlap. The original has 277 bright cells and the redraw has 265. 215 are bright in both, 62 only in the original and 50 only in the redraw.">
</picture>

**[086](https://xberenguer.github.io/blood-lightning/Traces.html#086)**　Follow the fork down from the middle. The blue cells near the bottom show where the redraw extends beyond the original bright line.

<picture>
  <source media="(max-width: 700px)" srcset="docs/overlap-086-small.png">
  <img src="docs/overlap-086.png" alt="Bolt 086. 83.1% overlap. The original has 2,377 bright cells and the redraw has 2,316. 1,951 are bright in both, 426 only in the original and 365 only in the redraw.">
</picture>

### Where do the clouds come from?

A seed is a number that lets you generate the same storm again. Blood starts with broad, smoothly varying shapes, adds smaller wisps and combines three layers. Their speeds differ slightly. Each takes about 13 to 17 seconds to drift one character to the left.

![The three generated layers and quiet sky samples at launch, 45 minutes and 90 minutes](docs/air.png)

The old sky started over at 90 minutes. The new one keeps growing beyond the right edge. The character layout uses its own fixed seed, so letters stay put while the clouds travel past.

### How the bolt lights the clouds

Watch **Generated A** in slow motion. Each row removes one layer on the **left** and keeps all six on the **right**. Follow the tip of the bolt to see how the glow and the letters fit together.

<table>
<tr><td width="960">
<strong>Broad clouds</strong> · The shape of the storm
<p><img src="docs/layer-broad.webp" alt="The large cloud banks change the outline of the lit sky."></p>
</td></tr>
<tr><td>
<strong>Backlit clouds</strong> · Light behind the clouds
<p><img src="docs/layer-backlit.webp" alt="Backlit clouds break the smooth glow into patches of light and shadow."></p>
</td></tr>
<tr><td>
<strong>Near clouds</strong> · Wisps in front of the bolt
<p><img src="docs/layer-near.webp" alt="Dark wisps cross the bright patch just left of the bolt."></p>
</td></tr>
<tr><td>
<strong>Cloud glow</strong> · How far the light spreads
<p><img src="docs/layer-glow.webp" alt="Without the glow only the narrow bolt lights up. With it, light fills the clouds."></p>
</td></tr>
<tr><td>
<strong>Sharp bolt</strong> · The bright line inside the glow
<p><img src="docs/layer-bolt.webp" alt="A close-up of the glow alone beside the same glow with the sharp, hooked bolt."></p>
</td></tr>
<tr><td>
<strong>Paint all cells as ASCII</strong> · From blocks of color to letters
<p><img src="docs/layer-ascii.webp" alt="A magnified section of the bolt changes from solid cells to individual characters."></p>
</td></tr>
</table>

[Mix several layers and step through the flash frame by frame](https://xberenguer.github.io/blood-lightning/#switches)

### Even the bolt is made of letters

Find **B** in the outlined area at column 406, row 82. Its 15 stroke pixels stay in place. As the light rises, the 20 background pixels brighten too. A stroke can vanish into shadow and reappear as the same letter.

![A letter near the bolt at two moments, its 5 by 7 mask and the 94 characters in the alphabet](docs/letter.png)

### One flash, three brightness curves

In this example the keyboard reaches its brightest level at 250 ms. The bolt peaks at 300 ms. Blood reads all three levels from the same clock. The shapes of the curves explain the 50 ms difference.

![The light on screen and the backlight at the keyboard and channel peaks, with three measured brightness curves](docs/light.png)

### What repeats, and what changes?

The wallpaper draws from **780 patterns** measured in the original storm. There are 294 with a visible bolt and 486 that brighten the clouds from inside. Blood picks the next gap, avoids recent patterns and changes the shape and placement of each bolt. A familiar fork can return in a different sky.

Most flashes hold one shape until they fade. The six pictures below show an unusual strike that changes shape several times. Its branches share a common position through every stage.

![Six generated stages of one changing bolt](docs/stages.png)

## The storm gallery

[Open the gallery](docs/Gallery.html) in the extracted project to inspect **24 consecutive flashes** from one generated storm. Flash 01 is the strike in **One flash in motion** above. The time on each picture is the time since launch. Here are the first twelve.

![First twelve flashes in chronological order](docs/gallery.png)

Choose a flash to inspect its glow, bolt and keyboard brightness. Drag the time marker to see how all three change together.

![Flash 01 and its brightness curves](docs/gallery-flash.png)

## Read one flash in Blood

**How can the wallpaper keep a branch still, change its brightness 60 times a second and keep the keyboard in step?** Blood separates three jobs. The scheduler chooses an event, the renderer builds its shape once and a clock samples the light curves. A dropped frame can skip a sample without stretching the rest of the flash. [The main loop](src/window.blood#L83-L103) reads elapsed microseconds from a monotonic clock. It can wait up to four ticks between frames in a quiet sky.

Start at the point where the screen and keyboard meet. Each excerpt links to its exact lines in the source.

[window.blood · lines 114–119](src/window.blood#L114-L119)

```blood
        let flash = event_cue(storm,tick)
        if frame!=0 { present_frame(pic,c,a,tick,flash) }
        if !sync(mut k,flash.keys) {
            warn(b"Keyboard write failed. Stopping.\n")
            return 1
        }
```

`flash` is one value. The renderer receives it by value and the keyboard receives its `keys` field. The first frame has already been presented before the loop begins. The first generated example in the visual guide is flash 280 in the storm that starts with seed 340. The same pattern appears as flash 197 with seed 9271. Its record in the original collection is 005. The two counters tell us when it appeared, while the source number tells us which pattern it used.

| Moment | Tick since launch | Time into flash | Glow | Channel | Keys |
| --- | ---: | ---: | ---: | ---: | ---: |
| Start | 116,325 | 0 ms | 1 | 0 | 0 |
| Rising | 116,335 | 167 ms | 49 | 42 | 75 |
| Brightest keys | 116,340 | 250 ms | 139 | 224 | 196 |
| Guide still | 116,342 | 283 ms | 132 | 247 | 186 |
| Brightest bolt | 116,343 | 300 ms | 126 | 252 | 177 |
| Fading | 116,354 | 483 ms | 46 | 55 | 73 |

These are three commands on a 0–255 scale. The screen also depends on the cloud field, palette and glyph under each sample. The physical LED has its own response time.

### 1. Find the boundary between calculation and I/O

[assets.blood · lines 13–19](src/assets.blood#L13-L19)

```blood
@derive(Copy)
pub struct Cue { exposure:u64, sky:u8, bolt:u8, keys:u8 }

@derive(Copy)
pub struct ArtData {
    plane:std.ffi.Ptr<u8>, glow:std.ffi.MutPtr<u8>, bolt:std.ffi.MutPtr<u8>, seed:u64
}
```

A `Cue` is small enough to copy. `exposure` selects the active stage, with zero for a quiet sky. The other three fields carry brightness. `ArtData` also derives `Copy`, but copying it copies pointer values. All those views still refer to the same buffers.

[main.blood · lines 53–66](src/main.blood#L53-L66)

```blood
pub fn main() -> u8 {
    provide { Storage, Sys, Gtk, Bus, std.Unsafe } {
        let set:[u64;16] = [STOP,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]
        if Sys.block(0,set,0)!=0 { return 1 }
        let request = mode()
        if request>1 { warn(b"Usage: blood-lightning [preview|wallpaper]\n"); return 2 }
        if !load_tables() { warn(b"Could not restore storm data.\n"); return 1 }
        let data = open_sky(launch_seed())
        defer { close_sky(data) }
        let c = canvas()
        defer { close_canvas(c) }
        return play(data,c,request==1)
    }
}
```

Read `provide` together with `needs` in the functions below. The entry point supplies storage, operating system, display and bus services. It also allows unsafe memory operations. [event_cue](src/weather.blood#L119-L134) takes an event and a tick and needs no operating-system service. This makes a timing test possible without opening a window.

`defer` registers cleanup as each resource is acquired. The [stage view](src/assets.blood#L46-L53) offsets the pointers into the parent allocation. Freeing every view would free shared storage more than once. The code keeps the owning value in `main` and releases it there. Explicit service requirements help you locate the low-level operations. The programmer still has to check lifetimes and offsets.

### 2. Keep randomness out of the drawing loop

[assets.blood · lines 21–32](src/assets.blood#L21-L32)

```blood
pub fn launch_seed() -> u64 needs { Sys } {
    (Sys.random(0,2147483647).to_u64()<<32) | Sys.random(0,2147483647).to_u64()
}

// Odd stride in a 64-bit space. No lookup in a repeating event list.
pub fn event_seed(seed:u64,ordinal:u64) -> u64 {
    let step = ordinal.wrapping_mul(11400714819323198485u64)
    let a = seed.wrapping_add(step)
    let b = (a^(a>>30)).wrapping_mul(13787848793156543929u64)
    let c = (b^(b>>27)).wrapping_mul(10723151780598845931u64)
    c^(c>>31)
}
```

The system supplies a launch seed once. The event ordinal gives each flash a separate, reproducible seed. The `u64` operations explicitly wrap at the word boundary. If GTK presents fewer frames, the next event still gets the same ordinal. The [fixed letter layout](src/letters.blood#L75-L99) uses a separate stream with seed 230717.

[Weather selection](src/weather.blood#L44-L89) keeps the previous four flash types, a count of short gaps and a bit mask for the 26 measured gaps. It avoids reusing a gap while eligible unused gaps remain. After four consecutive cloud-only flashes, the next event must be a visible bolt. The first flash leaves at least three quiet seconds after launch.

[assets.blood · lines 92–109](src/assets.blood#L92-L109)

```blood
pub fn schedule(e:Event,mut h:History) -> Event needs { std.Unsafe } {
    let first=if e.visible { 486u64 } else { 0u64 }
    let size=if e.visible { 294u64 } else { 486u64 }
    let cooldown=if e.visible { 270u64 } else { 446u64 }
    let count=if e.visible { h.visible } else { h.clouds }
    let slot=e.profile.to_u64()
    if h.until.read_at(slot)>count {
        let rank=event_seed(e.seed,601)%(size-std.num.min(cooldown,count))
        for index in first..(first+size) {
            if h.until.read_at(index)>count { continue }
            if rank==0 { slot=index; break }
            rank-=1
        }
    }
    h.until.write_at(slot,count+cooldown+1)
    if e.visible { h.visible+=1 } else { h.clouds+=1 }
    if slot==e.profile.to_u64() { e } else { with_profile(e,slot) }
}
```

`mut h` is visible at both the declaration and the [call site](src/window.blood#L97-L104). The scheduler updates one history in place. A cloud flash advances only the cloud counter. A visible flash advances only the bolt counter. After the histories fill, 24 bolt families and 40 cloud families are eligible at each respective draw.

If a candidate is too recent, [with_profile](src/weather.blood#L34-L42) replaces the whole profile. Taking only a new branch shape could pair a faint cloud flash with the keyboard pulse of an intense bolt. The family number can return later. Its surroundings, placement and smaller bends can change.

### 3. Move the sky without a wrap seam

[sky.blood · lines 5–14](src/sky.blood#L5-L14)

```blood
pub fn phase(tick:u64, width:u64) -> f64 {
    (tick/PAGE_TICKS).to_f64()*width.to_f64()+(tick%PAGE_TICKS).to_f64()*width.to_f64()/324000.0
}

@derive(Copy)
pub struct Sample { left:u64, right:u64, weight:f32 }

pub fn column(i:u64,width:u64) -> u64 {
    ((i/width)%4)*PAGE_BYTES + i%width
}
```

At 60 Hz, 90 minutes is 324,000 ticks. For the first layer, the last tick of a section samples just short of column 673. The next tick samples column 673, which is the first column of the next generated section. The quotient carries the distance forward. The **storage address** cycles through four slots.

[clouds.blood · lines 40–44](src/clouds.blood#L40-L44)

```blood
priv fn cloud_spline(a:f32,b:f32,c:f32,d:f32,t:f32) -> f32 {
    let l = a-2.0*b+c
    let r = b-2.0*c+d
    b+l*(1.0/6.0)+t*(0.5*(c-a)+t*(0.5*l+t*((r-l)*(1.0/6.0))))
}
```

The four inputs are adjacent noise samples. The cubic curve uses shared neighbors across a section boundary. Blood evaluates six scales of this texture, then shapes them into [stratus, scud and shelf](src/clouds.blood#L140-L192). Each 2048-byte row holds 673 + 594 + 774 samples and seven unused bytes.

[Sampling](src/sky.blood#L16-L25) advances 1.875 source samples per character. For stratus, `5400 × 1.875 / 673` gives 15.04 seconds per character. The display samples farther to the right as time advances, so features drift left. [The cache](src/window.blood#L105-L113) refreshes ahead during quiet intervals and catches up after a long suspension.

### 4. Turn fitted data into new light

[assets.blood · lines 57–66](src/assets.blood#L57-L66)

```blood
pub fn prepare(a:ArtData,e:Event) needs { Sys, std.Unsafe } {
    let n=stage_count(e)
    let _ = Sys.clear(a.bolt.raw(),0,CELLS*n)
    if e.visible {
        for i in 0..n {
            let view=light_at(a,i+1)
            discharge(view.glow,view.bolt,e.seed,e.field.to_u64()+i)
        }
    } else { diffuse(a.glow,e.seed,e.field.to_u64()) }
}
```

`0..n` visits every stage once. [light_at](src/assets.blood#L47-L53) selects a slice of two six-stage buffers. Both maps contain one byte per cell. Clearing the channel before a diffuse event prevents an old branch from leaking into the next cloud flash.

[bolts.blood · lines 285–293](src/bolts.blood#L285-L293)

```blood
pub fn discharge(glow:std.ffi.MutPtr<u8>,bolt:std.ffi.MutPtr<u8>,seed:u64,family:u64) needs { Sys, std.Unsafe } {
    let i = family*4
    let base = word(i)+65536*word(i+2)
    let shape = Shape { seed, base, flip:if (seed&1024)==0 { 1.0 } else { -1.0 },
        scale:1.0+0.045*jitter(seed,444), dx:14.0*jitter(seed,445), dy:8.0*jitter(seed,446) }
    strike(shape,bolt)
    expose(shape,bolt)
    spread(glow,bolt,shape)
}
```

**Visible lightning.** The fitter follows bright connected paths in the reference maps and stores 52,528 points across 299 channel models. [point](src/bolts.blood#L33-L49) reads a six-byte record with two coordinates in 1/32-cell units, intensity and width. A shared transform moves the whole fork. [Subdivision and rasterization](src/bolts.blood#L51-L105) add smaller bends and combine overlapping coverage by maximum, which avoids bright beads at joints.

`expose` adjusts the distribution of channel intensities. `spread` combines a broad cosine reconstruction with local light scattered from the new path. The soft light can extend well outside the stroke. One family needs six stages, so 294 visible families account for 299 channel models.

**In-cloud lightning.** [diffuse](src/diffuse.blood#L26-L62) reads 152 unpacked bytes per family. It chooses a related profile, varies the coefficients of a smooth surface, then reconstructs a field with local detail. A diffuse flash can still send a strong pulse to the keyboard.

**How to check the 1,200-byte example.** In [the path reader](src/bolts.blood#L131-L147), the first path begins 940 bytes into the record. Pattern 005 is visible model 3, counting from zero. Its record begins at byte 10,166 in `data/bolts.bin`. The path lengths are 34, 4 and 4. The three length words and the terminating zero take another eight bytes. That leaves 252 bytes for 42 positions, widths and intensities. The shared offset table, timing, glyphs and renderer are separate.

```sh
python - <<'PYCODE'
from pathlib import Path
from struct import unpack_from

data = Path("data/bolts.bin").read_bytes()
start, end = unpack_from("<II", data, 3 * 4)
cursor = start + 940
paths = []
while True:
    count, = unpack_from("<H", data, cursor)
    cursor += 2
    if count == 0:
        break
    paths.append(count)
    cursor += count * 6
assert cursor == end
print(paths, end - start)
PYCODE
```

[The fitter](tools/fit_bolts.py) extracts these paths offline. The native wallpaper uses the fitted data. No training runs on the desktop. The original and aligned light maps in the guide are comparison assets only. Its 166 matching bright cells give an overlap of 88.3% for this example. The average across all 299 channel maps is 85.2%.

### 5. Sample brightness without making the branch flicker

[weather.blood · lines 119–134](src/weather.blood#L119-L134)

```blood
pub fn event_cue(e:Event,tick:u64) -> Cue {
    if tick<e.start || tick-e.start>=e.duration {
        return Cue { exposure:0,sky:0,bolt:0,keys:0 }
    }
    let age=tick-e.start
    let bucket=2*(e.duration+(if e.visible { 73u64 } else { 0u64 }))
    let base=BASE[bucket].to_u64()+256*BASE[bucket+1].to_u64()
    let i=7*(base+e.duration*e.shape.to_u64()+age)
    let shift=if age<e.rise { e.attack.to_u64() } else { e.decay.to_u64() }
    let amount=if shift<256 { 256-shift } else { shift-256 }
    let f=(amount*CUES[i+3].to_u64()+127)/255
    if f==0 { return Cue { exposure:stage_at(e,age),sky:CUES[i],bolt:CUES[i+1],keys:CUES[i+2] } }
    // Both boundaries, native cue, extrema and silence transitions are fixed.
    let j=if shift<256 { i-7 } else { i+7 }
    Cue { exposure:stage_at(e,age),sky:pulse(i,j,f),bolt:pulse(i+1,j+1,f),keys:pulse(i+2,j+2,f) }
}
```

After unpacking, each of the 41,340 reference ticks takes seven bytes. The first three store glow, channel and keys. The next sets a shared timing window. The last three store the slopes for those channels. The event chooses small, separate adjustments for its rise and decay. Where the timing window is zero, the recorded samples pass through unchanged.

Elsewhere [pulse](src/weather.blood#L91-L104) uses monotone cubic interpolation. It measures time in 1/256 of a tick and caps the step at the difference between neighboring values. Intermediate brightness can vary. The programmed duration, extrema and transitions to silence stay fixed. At tick 116,378 in the example, the first guard returns four zeros.

### 6. Color the strokes and the gaps

[letters.blood · lines 121–127](src/letters.blood#L121-L127)

```blood
    for i in 0..3290u64 {
        let bit = (GLYPHS[i/8]>>(i%8).to_u8())&1
        c.masks.write_at(i,bit)
        c.counts.write_at(i/35,c.counts.read_at(i/35)+bit)
    }
    for i in 0..36864u64 { c.palette.write_at(i,paint(i%1024,i/1024)) }
    layout(c.letters)
```

94 glyphs × 35 bits gives 3,290 bits, which fit in 412 bytes. The mask supplies a bit for each pixel. Counting the set bits gives the stroke area, from 0 through 35. Blood precomputes 36 × 1024 pairs of foreground and background colors so the inner loop can look them up.

[letters.blood · lines 190–199](src/letters.blood#L190-L199)

```blood
            let i = y*COLS+x
            let n = c.letters.read_at(i).to_u64()
            let z = c.edges.read_at(i).light
            // Inverse smoothstep thresholds for v > .03 and v^1.3 >= .1.
            let empty = z<0.082916 || (z<0.209713 && !edge(c,x,y))
            let area = if empty { 0u64 } else { c.counts.read_at(n).to_u64() }
            let p = c.palette.read_at(1024*area+c.tones.read_at(i).to_u64())
            let shade = c.shade.read_at(i)
            let bg = dim(p.paper,shade)
            let fg = if empty { bg } else { dim(p.ink,shade) }
```

The gradient test lets faint strokes survive on cloud edges. A hidden glyph gets zero area and the same color for ink and paper. As the light returns, the same letter reappears. The [final writes](src/letters.blood#L200-L210) use five columns and seven rows per cell. Cropping two pixel rows from the top turns 512 × 238 cells into exactly 2560 × 1664 pixels.

### 7. Send one value to the keyboard

[keyboard.blood · lines 56–67](src/keyboard.blood#L56-L67)

```blood
pub fn level(value:u8, top:u32) -> u32 {
    (value.to_u32()*top+127)/255
}

pub fn sync(mut k:Keyboard, keys:u8) -> bool needs { Bus } {
    let next = level(keys,k.max)
    if k.bus!=0 && next!=k.last {
        if !set_led(k.bus,next) { return false }
        k.last = next
    }
    true
}
```

`level` rounds to the nearest device setting. For example, a command of 182 on a device with 100 steps becomes 71. `sync` mutates `last` only after a successful write. Its `needs { Bus }` declaration makes the external dependency explicit.

[The keyboard setup](src/keyboard.blood#L40-L54) reads the Linux LED maximum and saves the initial value. Preview mode returns a disabled handle. If no usable device is found, playback continues with the sky alone. A failed write during playback exits the loop and [deferred cleanup](src/window.blood#L80-L83) attempts to restore the original brightness. A forced kill cannot run cleanup.

## What fits in 407 KB

The ARM64 wallpaper takes **407,192 bytes** on disk, down **62.7%** from 1,090,264 bytes. For a given seed it draws the same storm. The display and keyboard still share one clock.

<!--BAR-->

| Inside the executable | Bytes | What it does |
| --- | ---: | --- |
| Bolt paths | 146,364 | Positions, widths and intensities for 52,528 points |
| Light around the bolts | 143,320 | Broad glow and brightness distributions for 299 channel models |
| In-cloud flashes | 39,104 | Coefficients for 486 diffuse patterns |
| Timing and selection | 28,748 | Screen and keyboard curves, event lengths and profile assignments |
| Small tables | 794 | Letter masks, gap weights, offsets and stage boundaries |
| Native instructions | 34,068 | Startup decoder, generator, drawing, timing and device control |
| Other file data | 14,794 | Cloud calibration, constants, Linux loader information and alignment |
| **Total** | **407,192** | **One executable** |

The **358,330 bytes** of stored tables expand to **973,752 bytes**. The remaining **48,862 bytes** include the code that does the unpacking. The release archive weighs **400,872 bytes** with the notices and licenses. The source ZIP also carries the visual guide, animations and original model tables.

### How one bend survives compression

Picture a bolt crossing one character cell. Moving its center by even a fraction of a cell can change the light that reaches a letter. The [packer](compact/pack_bolts.py) records the move from the previous cell and keeps both offsets at the original 1/32-cell precision. It groups points by the directions of the incoming and outgoing lines.

[unpack_bolts.blood · lines 127–137](compact/unpack_bolts.blood#L127-L137)

```blood
                let index=take_code(src,offsets,before,after)
                if index>255 { return false }
                let sub=0u64
                if index<240 {
                    sub=bolt_pair(src,offsets+8192+index,240)
                } else {
                    if spill>=size { return false }
                    let low=src.read_at(spill).to_u64()
                    if low>=64 { return false }
                    sub=(index-240)*64+low
                    spill+=1
```

Here `index` is one byte. Values 0–239 pick a common pair of offsets. For rarer pairs, Blood uses the last 16 codes and six extra bits. For example, code 243 and an extra value of 5 recover `3 × 64 + 5 = 197`. The next lines split that number into the two original five-bit offsets. No point gets rounded away.

**Where the rest goes.** The [timing packer](compact/pack_timing.py) keeps the three light curves and verifies that the other four fields at every tick can be rebuilt. [Blood reconstructs them](compact/unpack_timing.blood) before playback. [The loader](compact/load.blood) uses liblzma to unpack six streams, checks their lengths and checksums, then releases the scratch buffer. No decompression runs in the drawing loop.

**What this costs.** The program needs a one-time decode and writable memory for the restored arrays. A full RGBA frame alone takes 17,039,360 bytes. The [native build](compact/native.py) keeps fast loop optimization for drawing and favors size elsewhere. The compact build keeps bounds and arithmetic checks, but replaces verbose crash backtraces with a trap. Use the stock Blood tests for full diagnostics.

## Build and run

**Tested platform** — 13-inch M4 MacBook Air, Omarchy, Hyprland, ARM64 Linux. Desktop mode needs a Wayland compositor with layer shell. Keyboard sync uses `/sys/class/leds/kbd_backlight` and permission to set brightness through logind. Other machines and compositors are unverified. The build targets Linux. macOS would need a different display and keyboard integration.

Use Blood **0.0.22**, Python 3.11 or newer, LLVM (including `llvm-link`, `opt` and `llvm-strip`), Clang, LLD and the development libraries in [package.blood](package.blood). They include GTK 4, gtk4-layer-shell, GIO, GLib, GObject, Cairo, liblzma and libm. This build used LLVM 23. Set `BLOOD` to the compiler path if necessary. Run from the source root.

```sh
python build.py --verify
./dist/blood-lightning preview
```

[build.py](build.py) validates the data, generates temporary Blood constants, runs the tests, checker and linter, then builds and packages the release. With `--verify`, a second native entry point sends all eight restored tables to [a byte comparison](compact/verify.py). Any difference stops the build. The wallpaper itself runs in Blood. The preview opens a window without writing to the keyboard. Close it or use Ctrl+C before starting desktop mode.

**Flashing light.** Desktop mode can drive the whole keyboard to maximum brightness. Run one instance only. If a service already controls this wallpaper, leave it in charge.

```sh
./dist/blood-lightning wallpaper
```

**Using a coding agent on another setup?** Give it this repository and the following request.

> Check my operating system, CPU, Wayland compositor, layer-shell support and keyboard LED interface. Read the Blood package and build scripts. Explain any platform-specific changes, then build and test the windowed preview first. Keep my existing wallpaper and keyboard settings intact until I approve a switch.

## What the tests cover

- **Native tests.** The measured release passed 12 Blood tests, the checker and the linter. See the [renderer](src/renderer_tests.blood), [phase](src/phase_tests.blood) and [weather](src/weather_tests.blood) tests.
- **Lossless packing.** The compact and unpacked programs matched on 973,752 table bytes. Seeds 340 and 9271 covered all 780 patterns each. We compared 82,680 sets of screen and keyboard commands, 1,570 glow and channel map pairs and 104 full-resolution frames. Every comparison matched. This checks the change in storage. The tracing differences in pattern 005 were already present in the procedural model.
- **Timing.** A 100,000-event simulation covered 192.32 hours of storm time. A separate sample of 12,000 generated light fields found no identical glow hashes or duplicate visible channel hashes. Similar forks can recur.
- **Cloud continuity.** Over 42 consecutive sections of each layer, the mean jump at a join was no larger than the mean between interior columns. Quiet-sky visibility was measured over 16 held-out seeds and eight phases each. The motion comparison had only two reference transitions near the former wrap point.
- **Branch fidelity.** For each aligned channel, threshold both maps above 90/255 and divide twice the count of shared cells by the sum of the two counts. This Dice score averaged 85.2%. The same artwork supplied the fits and the comparison. The score measures bright shapes with placement variation disabled.
- **Rendering time.** Median allocation and drawing took 7.15 ms across 361 visible-bolt frames. All 1,200 sampled frames were below 16.67 ms. GTK, compositor and hardware latency were outside this measurement.
- **Device behavior.** A private Wayland test observed all six stages and checked an emulated LED, including restoration after an interruption and a write failure. A separate 12-second sample on the M4 Air observed three backlight pulses, a maximum of 200 and a return to zero. The laptop illustrations show commanded levels.

To exercise the display and simulated keyboard, install Sway, dbus-daemon and PyGObject. Use `--record` with wf-recorder to save a private test capture.

```sh
python tools/integration.py
```

For the test methodology and optional fitting commands, see [FIDELITY.md](FIDELITY.md). Reproducing the reference comparison requires the separate full-detail edition. The tables in `data/` provide all artwork inputs for a normal build.

### How the interactive guide runs

The gallery uses the first 24 consecutive events of seed 340. The browser reads the original arrays directly. The guide uses a [Blood entry point](tools/guide/webmain.blood) in place of GTK and the keyboard service. Its [build script](tools/guide/build_web.py) stages a copy of the renderer, adds the layer switches, adapts Blood 0.0.22’s LLVM output for WebAssembly and bundles it with a [small JavaScript host](tools/guide/runtime.js). The host supplies memory and math functions. To reconstruct a later event, the guide replays the scheduler from launch so recent shape choices and gap history stay intact. Browser controls, plots and the gallery use JavaScript. The native wallpaper never loads these files.

To rebuild just the interactive renderer with Blood, Python, LLVM and `wasm-ld` installed, run `python tools/guide/build_web.py`. The page’s stills, gallery captures and source excerpts describe the measured release. They are separate from this command.

## Sources and credits

[Credits](CREDITS.txt) · [Photographic sources](SOURCES.csv) · [License notices](LICENSES/)

The cloud statistics, branch paths, light distributions and timing curves were fitted from the full-detail artwork. The fixed character rendering adapts Living ASCII by Yusen. Keep the attribution and license notices with distributions.
