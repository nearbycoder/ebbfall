<p align="center"><a href="https://nearbycoder.github.io/ebbfall/"><img src="docs/img/title.jpg" alt="EBBFALL" width="100%"></a></p>

# EBBFALL

**Forty-one years ago the sea left. Now it is coming back.**

A free, open-source vehicle-tactics game. You lead Halyard Company: six patched-up salvage rigs on the bed of a vanished sea, hauling for people who can't pay much, against an Authority that sells the water by the litre.
Drive one rig, swap to another in a blink, and the rest fight beside you. Ten missions, an endless mode, and a tide that really does cover the map.

### [Play it in your browser](https://nearbycoder.github.io/ebbfall/play/) · [Website](https://nearbycoder.github.io/ebbfall/) · [Download for Mac, Windows, Linux and Android](https://github.com/nearbycoder/ebbfall/releases/latest)

| | |
|---|---|
| ![](docs/img/shot1.jpg) | ![](docs/img/shot2.jpg) |
| ![](docs/img/shot3.jpg) | ![](docs/img/shot4.jpg) |

## Controls

Prompts in the game always show the buttons of whatever you touched last, and change over at once.

| | Xbox controller | Keyboard and mouse | Touch |
|---|---|---|---|
| Drive | Left stick | WASD or arrows | Left thumb, anywhere on the left half |
| Aim | Right stick | Mouse | Right thumb, anywhere on the right half |
| Main gun | RT | Left button | Push the right thumb past its ring |
| Second weapon | LT | Right button | LT |
| Ability | A | Space | A |
| Deck gun | X | X | X |
| Squad order | Y | F | Y |
| Swap rig | LB, RB, or the D-pad | Q, E, or 1 to 4 | Tap a crew float |
| See everything | View | Tab | A second finger |
| Pause | Menu | Esc | Menu, top right |

## Downloads

The desktop builds are not signed with a paid developer certificate, so your system will ask first:

- **Mac** (Apple silicon): open the app once and click Done, then go to System Settings, Privacy & Security, scroll down and click Open Anyway. On macOS 14 or older, Control-click the app and choose Open. Or run `xattr -dr com.apple.quarantine Ebbfall.app` once.
- **Windows**: choose "More info", then "Run anyway".
- **Linux**: `chmod +x Ebbfall.x86_64`, then run it.
- **Android** (8 or newer, 64-bit): open the `.apk` on the phone and allow your browser to install it when asked.
- **iPhone and iPad**: open the [browser game](https://nearbycoder.github.io/ebbfall/play/) in Safari, tap Share, then Add to Home Screen. Apple only lets signed apps be installed from a file, so the `.ipa` in the release is unsigned: it is for people who sign apps themselves, with their own Apple ID in AltStore, Sideloadly or Xcode.

## Build it yourself

You need [Unity 7](https://unity.com/releases/editor/beta) (`7000.0.0b1`) with the modules for the platforms you want: Web, Mac, Windows, Linux, Android, iOS.

```bash
tools/unity.sh mine Dev        # a development player for this Mac, in .work/mine
tools/play.sh mine -mission m01 -autopilot -seconds 60 -shotdir shots/m01 -shotevery 10
tools/check.sh                 # type-check every script in a couple of seconds
tools/unity.sh mine Web        # or Mac, Windows, Linux
tools/android.sh mine          # a signed .apk; makes its own key the first time
tools/ios.sh mine              # an unsigned .ipa, on a Mac with Xcode
```

You can also open `game/` in the Unity editor and press Play in `Assets/Ebbfall/Scenes`.

Everything in the game is made by code in this repository: the machines, places and portraits are modelled and rendered by the Blender scripts in [`art-src/blender`](art-src/blender), and the music and sounds are synthesised in [`art-src/audio`](art-src/audio).
Change a number, run the script, and the sprite sheets come out again.

- [docs/GDD.md](docs/GDD.md): the world, the machines, the rules
- [docs/MISSIONS.md](docs/MISSIONS.md): the campaign script (it spoils the story)
- [docs/UI.md](docs/UI.md): how the interface works, and why there are no boxes in it
- [docs/TECH.md](docs/TECH.md): how the code is laid out

## Licence

[MIT](LICENSE): code, art, music, maps and words. Use it, change it, sell it. Two things in here came from other people, under their own licences:

- **Fonts**: Big Shoulders, Barlow and Spline Sans Mono, under the SIL Open Font License. The licence texts sit beside the fonts.
- **Human base meshes** used to sculpt the portraits and the people in the story scenes: Blender Studio, CC0. See [art-src/blender/CREDITS.md](art-src/blender/CREDITS.md).

EBBFALL is not affiliated with or endorsed by Microsoft or Unity. Xbox is a trademark of Microsoft; its button names are used here only to say which button to press.
