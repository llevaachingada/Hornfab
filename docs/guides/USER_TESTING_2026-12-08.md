# User testing guide

About 30 minutes. Needs the GUI and the [Explorer data bundle](EXPLORER_DATA_BUNDLE.md). No GPU.
Write down anything confusing, wrong or slower than a minute, with the page address.

## 1. Quick two-way (10 minutes)

1. Open **Horn + woofer > Quick two-way**. A result appears for a starter horn and the FaitalPRO 10PR320.
2. Pick the **FaitalPRO 10PR330 (measured)**. The page should use 5.0 mm of cone travel, not the 7.4 mm on the datasheet.
3. Try a 12-inch woofer. The suggested crossover should usually drop.
4. Type 700 in **Crossover**. Do the cautions make sense?
5. In the table of all woofers, click **Use** on another one.
6. Find a horn in **Explorer** and choose **Try with a woofer**.

*Tell us:* would you trust the suggested crossover? What else would you need before building?

## 2. Design Intelligence (10 minutes)

1. In Explorer, open horn `e85cdd7c61f6`, then **Improve**.
2. Click **Compute knob doses** (up to about a minute).
3. Make a plan, check it and save it. Nothing should launch.
4. Repeat on any other horn. Many get no suggestion; the page should say why.

*Tell us:* was it clear what DI was suggesting, and that the effect is not yet proven?

## 3. Start a search with your own target (5 minutes)

1. On a horn's **Overview**, choose **Refine it**, open *advanced* and pick a target profile file (optional).
2. Click **Prepare and check**. Is it clear what will change? Stop before Launch.

## What the numbers are based on

| Shown | Based on | Trust |
|---|---|---|
| Horn beam and loading | BEM solve with an ideal driver | Good below about 11 kHz |
| Woofer beam, 10-inch | Ideal piston, within 10% of three lab-tested woofers | Good to about 1.6 kHz |
| Woofer beam, 12-inch | The woofer's own lab test, or the average of three | Fair; only three tests exist |
| Bass and maximum level | Datasheet T/S values; lab travel limits for three woofers | Good for comparing; expect a few dB of error |
| Starting horn level | Datasheet sensitivities | Rough; adjust by ear or mic |
| Delay and summed response | Not predicted | Needs a microphone at the finished speaker |
