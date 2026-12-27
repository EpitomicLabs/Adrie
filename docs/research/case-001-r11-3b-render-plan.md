# Angell R11.3B | Render plan, nothing rendered

[Stage 2](ROADMAP.md) · [Results](case-001-r11-3a-results.md) · [Perception](case-001-r11-3a-perception.md) · [Pilot](angell-narration-search-library.md)

**Recommendation: render E2 and E1 next to the pilot. Leave E3 out.** E2 answers something both readers said on their own, that the jump to August is easy to miss, and it costs nothing in the picture. E1 tests the blazer, but its close-up still has hands in it. E3 repeats a photo for the third time and puts two dates on screen.

This is a plan. It says nothing about which version people prefer.

## What stays the same in all versions

- 690 frames at 30 fps, 23.0 seconds, 720×1280.
- The recording in Angell-Narasi.mp4, copied and not encoded again.
- Archive picture v60 to v299 on frames 450 to 689, one source frame per output frame.
- Frames 0 to 449, all captions, the account name, the date text and the education message.
- Only prepared public/ pictures. No school name, no uncropped second photo.

`plan.py` writes one row per frame and checks that each version differs from the pilot in exactly one field over one unbroken range.

| Version | Changed | Frames | Count |
| --- | --- | --- | ---: |
| 0 | Nothing | – | 0 |
| E1 | Crop of the archive | 450–558 | 109 |
| E2 | Size of the date line | 450–553 | 104 |
| E3 | One card | 450–502 | 53 |

Positions below use the 540×960 layout of the pilot.

## E1 | Face first, then blazer

- **Crop:** 288×402 pixels from (150, 30) of the 576×804 prepared frame, shown in the unchanged picture box. It stays fixed. Following the face would add a second change.
- **Back to wide:** a plain cut at frame 559, on the first word of "Yang ingin ia ubah?". The hand has finished its sweep by then, and the picture is at its quietest. The caption changes at 554, so the two changes sit 5 frames apart. A cut at 554 would align them but opens on the sweeping hand.

| Frames | In the close-up |
| --- | --- |
| 450–475 | Clean apart from fingertips at the edge until about 458. The lapel pull is outside the picture |
| 476–496 | Both hands beside the neck, headband visible |
| 497–526 | Clean. The hand going up the lapel is outside |
| **527–550** | **A blurred fist under the chin, on "jabatan itu"** |
| 551–558 | Clean |

- **Hands:** in the picture for about 45 of 109 frames. A higher crop cannot avoid the fist, which reaches chin height.
- **Face:** its centre moves from 284 to 332 of 576. It stays inside the fixed crop but drifts to the right.
- **Softness:** 2.5 times enlarged on output, against 1.25 for the pilot. Fine detail in the face drops from 1.97 to 0.73 percent. The opening scout selfie has 0.95, so this would be the softest face in the video. A 348-pixel crop gives 0.91 but shows more of the lapels and hands.
- **What it can show:** whether the blazer reading fades when the lapel pull is hidden. The prototype expects it to move, not to vanish: no reading at 450, `unknown` at the fist, `weak` later in the wide picture.
- **Verdict:** feasible, not clean.

## E2 | Date emphasis only

- **Treatment:** the existing line "ARSIP / AGUSTUS 2026", same gold and font, from size 15 to 34, top at 62.
- **Room:** about 420 of 540 wide with letter spacing. It ends near 103. The hair starts at 118 or lower in these frames, so no face or hand is covered.
- **Timing:** appears at full size with the archive at 450, no animation. Back to size 15 at 554 with the next caption. "Agustus" is spoken at 472–491.
- **What it can show:** whether viewers place the video before the December photos.
- **Limit:** a date says when the video is from. It does not say when the job began, and a stronger August next to "jabatan itu" might even suggest a start. Ask about both.
- **Blind spot:** the prototype gives E2 and the pilot the same answers. It assumes that a visible date is read.
- **Verdict:** cleanest single change.

## E3 | December card over the archive

- **Card:** the scout photo, 150×101 at (16, 130), upper left on the curtain. Free of face and hands in all 53 frames. The upper right is crossed at 560 to 584 and is not needed.
- **Own date:** "15 DES 2026" on the lower edge of the card, 18 high. Without it the card stands under "ARSIP / AGUSTUS 2026", which is a wrong credit.
- **Disappears:** at 503, on "sudah", before "jabatan" at 525. The card must not sit beside the claim.
- **Reading time:** 53 frames for a picture and a second date, while the caption and voice say August.
- **Not the formal portrait:** two blazers side by side would strengthen the reading that should be weakened.
- **Verdict:** possible, not recommended. The photo already ran at 0–165 and 208–293, and both readers noticed the repeat.

## Checks for the render

1. Decoded audio of every version is identical to the pilot.
2. 690 frames, 30 fps, 23.0 seconds.
3. Frames outside the listed range match the pilot. If the encoder prevents that, compare the frames before encoding.
4. Inside the range, only the changed area differs: the picture box for E1, the header band for E2, the card for E3.
5. View frames 450, 458, 476, 496, 527, 550, 558 and 559 of E1 at full size. Stop if the face looks too soft.
6. View the pilot and the versions at normal speed with sound, in changing order.

If viewers are approved later, ask first without hints: what happened, when was the last video recorded, what is she doing in it. Only then ask when she got the job. The right answer is that the video does not say.
