"""The EBBFALL score. Twelve original pieces.

THE TIDE MOTIF is five scale degrees, 0 1 4 6 5: up a step, up a fourth, up a third, then falling back one step. It has
no third, so it belongs to every mode in the game. No mission ever plays it whole; each bends it and the player only
hears it finished when the water comes home:

  title      stops after three notes; the horn carries on without it
  flats      0 1 4 7 5     overshoots and falls too far
  causeway   7 6 3 1 2     inverted: the Authority hears it upside down
  storm      5 6 4 1 0     backwards, as the bass under the reel
  pilings    0 1 4 5 6     last two notes swapped, in a waltz
  night      0 1 4 6 _     the last note is missing
  thermals   3 4 7 9 10    keeps climbing instead of falling
  marrow     0 1 4 6 5     only as an engine: fragments ground out in five, never joined
  flood      0 1 4 | 1 3 6 | 2 3 6 ...  the first three notes, a step higher every time, as the water rises
  finale     0 1 4 6 7     refuses to fall
  garage     hummed by the bass, wrong rhythm, third note skipped
  ending     0 1 4 6 5     whole, then answered

Each function returns (song, [(stem, lufs, how far the tune sits above the band in dB, loudness arc as (bar, dB))]).
"""
from sequencer import Song

CALM, HOT = -20.0, -16.5


def flats():
    """Dawn on open salt. D Dorian, 96 bpm. Concertina over hammered dulcimer."""
    s = Song('flats', 96, 32, 4, 62, 'dorian', hall=2.8)
    s.harmony('0 | 0 | 3/0 | 0 | 2 | 3 | 4 | 0')
    s.harmony('0 | 6 | 3 | 0 | 2 | 6 | 3 | 3.s4:2 3:2')
    s.harmony('2 | 6 | 3 | 0 | 2 | 6 | 4 | 4.7')
    s.harmony('0 | 3 | 0 | 6 | 2 | 3 | 0 | 6')
    s.check()
    A = '0:1.5 1:.5 4:2 | r:4 | 5:1.5 4:.5 3:2 | 2:1 1:1 0:2 | 2:1.5 4:.5 7:2 | 6:1 5:1 3:2 | 4:1.5 5:.5 4:1 1:1 | 0:3 r:1'
    B = '0:1 0:.5 1:.5 2:1^ 4:1 | 3:1.5 2:.5 1:2 | 3:1 5:1^ 6:.5 5:.5 3:1 | 4:3 r:1 | 4:1 4:.5 5:.5 6:1^ 4:1 | 6:1.5 5:.5 4:1 3:1 | 3:1.5^ 4:.5 5:1 4:1 | 3:2 1:1 r:1'
    C = '6:1.5 7:.5 6:1 4:1 | 6:1 5:.5 4:.5 3:2 | 5:1.5^ 6:.5 5:1 3:1 | 4:1 3:.5 2:.5 0:2 | 6:1.5 7:.5 8:1 6:1 | 8:1 7:.5 6:.5 4:1 6:1 | 8:3 6:1 | 4:1 5:1 6:1 5:1'
    D = '0:1.5 1:.5 4:2 | 7:1.5 5:.5 3:2 | 4:1 3:.5 2:.5 4:2 | 3:1 2:.5 1:.5 3:2 | 2:1.5 3:.5 4:1 6:1 | 5:1.5 4:.5 3:2 | 2:1^ 1:.5 2:.5 0:2 | 1:1 -1:1 1:1 r:1'
    tune = s.line(B, 8, vel=.7) + s.line(C, 16, vel=.78) + s.line(D, 24, vel=.68)
    # calm
    s.play('calm', 'dulcimer', s.line(A, 0, vel=.72), name='dulc_tune', level=4, pan=.15, role='lead', delay=(1.5, -13))
    s.play('calm', 'concertina', tune, role='lead', lay=.008)
    s.play('calm', 'dulcimer', s.arp((0, 32), '0 2 4 3 2 4 3 1', .5, 57, .45), level=-1)
    s.play('calm', 'cittern_let', s.arp((8, 32), '0! . . 3 . 2 . 4', .5, 50, .5), level=-1)
    s.play('calm', 'harp_bass', s.bass((0, 8), 'r:3 5:1', 36, .55) + s.bass((8, 32), 'r:1.5 5:.5 o:1 a:1', 36, .62))
    s.play('calm', 'strings', s.pad((0, 32), 50, 69, 4, .45))
    s.play('calm', 'cello', s.line('4:4 | 1:4 | 1:4 | 4:2 2:2 | 4:4 | 3:4 | 1:4 | 1:2 0:2', 16, -1, .55) + s.line('r:4 | 5:4 | 4:4 | 3:4 | 2:4 | 3:4 | 4:4 | 3:4', 24, -1, .5), role='counter')
    s.play('calm', 'buoy', [(0, 4, 74, .55), (32, 4, 74, .5), (64, 4, 77, .55), (96, 4, 74, .5), (112, 4, 69, .4)])
    s.play('calm', 'wood', s.grid('.... ..x. .... .ox.', 71, 8, times=24, vel=.5), level=-2)
    s.play('calm', 'chain', s.grid('..o. ..x. ..o. ..xo', 60, 8, times=24, vel=.5), level=-1)
    # combat
    s.play('combat', 'winch', s.bass((0, 16), 'r:.5! r:.5 r:.5 o:.5 r:.5 r:.5 5:.5 a:.5', 31, .7) + s.bass((16, 24), 'r:.75! r:.75 r:.5 o:.75 5:.75 a:.5', 31, .75) + s.bass((24, 32), 'r:.5! r:.5 o:.5 r:.5 5:.5 r:.5 o:.5 a:.5', 31, .78))
    s.kit('combat', 0, 8, hull_kick='X... ..x. ..X. ....', chain=('x.o. x.o. x.o. x.oo', .55), plate=('.... .... .... .... | .... .... X... ...o', .6))
    s.kit('combat', 8, 16, hull_kick='X..x ..x. X... ..x. | X..x ..x. X..x ..x.', plate='.... X..o .... X... | .... X..o ..o. X.oo', chain=('x.oo x.oo x.oo x.oX', .6))
    s.kit('combat', 16, 24, hull_kick='X... .... ..x. ....', plate=('.... .... X... ...o', .72), chain=('x... x... x... x.o.', .5))
    s.kit('combat', 24, 32, hull_kick='X..x ..x. X..x ..x.', plate='.... X..o .... X..o | .... X..o ..o. X.xx', chain=('xoxo xoxo xoxo xoxX', .62))
    fill = '.... .... .... .... | .... .... x.xx X.XX'
    for b, m in ((6, 45), (14, 43), (22, 45), (30, 43)):
        s.play('combat', 'hull_tom', s.grid(fill, m, b) + s.grid('.... .... .... .... | .... .... .... ..X.', m - 5, b))
    s.play('combat', 'hull_tom', s.grid('X... ..x. .... x...', 40, 16, times=8) + s.grid('.... .... ..x. ..x.', 47, 16, times=8, vel=.6))
    s.play('combat', 'spicc', s.arp((0, 16), '0! 2 3 2 1! 2 3 2', .25, 57, .5) + s.arp((24, 32), '0! 2 4 2 3! 2 4 2', .25, 57, .6))
    s.play('combat', 'cittern', s.arp((8, 32), '0! 1 2 . 1! 2 . 2', .25, 50, .55) + s.arp((8, 32), '2! 3 3 . 3! 3 . 3', .25, 50, .5), level=1, pan=-.5)
    s.play('combat', 'low_brass', s.line('0:4 | 0:3 -1:1 | 1:4 | 0:4 | -5:4 | -4:4 | -3:4 | -7:4', 0, -1, .7) + s.pad((16, 24), 45, 62, 3, .72))
    s.play('combat', 'stab', [(b * 4 + o, .5, m, v) for b in (8, 10, 12, 14) for o, v in ((0, .8), (1.5, .65), (2.5, .6)) for m in (50, 57)], level=-2)
    s.play('combat', 'horn', s.line(D, 24, 0, .85), role='lead')
    s.play('combat', 'horn', s.line(C, 16, -1, .75), name='horn_low', level=-4, pan=-.3)
    s.play('combat', 'strings', s.pad((16, 32), 62, 81, 3, .65), level=1)
    s.play('combat', 'surge', [(30, 2, 0, .7), (62, 2, 0, .8), (94, 2, 0, .9), (126, 2, 0, .7)])
    return s, [('calm', CALM, 1, [(0, -3), (8, -1.5), (16, 0), (24, 0), (30, -1.5), (32, -3)]), ('combat', HOT, -2, [(0, -2), (8, -1), (16, -1), (23, 0), (24, 1), (31, 1), (32, -2)])]


def causeway():
    """Toll Road. A Mixolydian, 108 bpm march. Pressed officers' brass, then the Freehold answers on concertina."""
    s = Song('causeway', 108, 32, 4, 57, 'mixolydian', hall=1.9, bright=1.15)
    s.harmony('0 | 0 | 6 | 3 | 0 | 0 | 3 | 4')
    s.harmony('0 | 0 | 6 | 3 | 0 | 6 | 3 | 0')
    s.harmony('3 | 3 | 0 | 0 | 6 | 3 | 4 | 4')
    s.harmony('0 | 6 | 3 | 0 | 5 | 3 | 6 | 6')
    s.check()
    A = '0:.75! 0:.25 0:1 4:1.5 3:.5 | 2:1 1:.5 2:.5 0:2 | 6:.75! 6:.25 6:1 8:1 7:.5 6:.5 | 5:2 3:2 | 0:.75! 0:.25 0:1 4:1.5 5:.5 | 7:1.5 6:.5 4:2 | 5:1 4:.5 3:.5 5:1 3:1 | 4:3 r:1'
    A2 = '7:.75! 6:.25 3:1 1:1 2:1 | 2:1.5 3:.5 4:2 | 6:.75! 6:.25 6:1 5:.5 4:.5 3:1 | 5:3 r:1 | 4:1 2:1 0:1 2:1 | 3:1.5 2:.5 1:1 -1:1 | 0:1 1:.5 2:.5 3:1 5:1 | 4:3 r:1'
    B = '3:1.5 4:.5 5:2^ | 7:1.5 5:.5 3:2 | 4:1.5 5:.5 4:1^ 2:1 | 2:1 1:1 0:2 | 6:1.5 5:.5 3:2 | 5:1.5^ 4:.5 3:2 | 4:1 6:1 8:1^ 6:1 | 8:2 4:1 r:1'
    C = '0:1.5 1:.5 4:2 | 3:1.5 1:.5 -1:2 | 3:1 5:1 7:1 5:1 | 4:3 r:1 | 5:1.5 4:.5 2:2 | 3:1 5:1 7:1.5 8:.5 | 8:1.5 6:.5 3:2 | 6:1 5:.5 4:.5 1:1 r:1'
    # calm
    s.play('calm', 'muted', s.line(A, 0, vel=.62) + s.line(A2, 8, vel=.62), role='lead', delay=(1, -17))
    s.play('calm', 'concertina', s.line(B, 16, vel=.72) + s.line(C, 24, 1 - 1, .66), role='lead', lay=.008)
    s.play('calm', 'harp_bass', s.bass((0, 32), 'r:1! 5:1 o:1 a:1', 33, .62, .7), eq=[('peak', 900, 1, 2)])
    s.play('calm', 'cittern', s.arp((0, 16), '. 1! . 2 . 1! . 2', .5, 57, .5, .3) + s.arp((16, 32), '0! 2 1 2 3 2 1 2', .5, 52, .5), level=-2)
    s.play('calm', 'strings', s.pad((8, 32), 50, 69, 4, .45), level=-1)
    s.play('calm', 'cello', s.line('5:4 | 3:4 | 2:4 | 2:2 4:2 | 1:4 | 3:4 | 4:4 | 6:4', 16, -1, .5), role='counter')
    s.play('calm', 'plate', s.grid('x..o ..oo x..o ..o. | x..o ..oo x.x. oooo', times=16, vel=.42), level=-6, room=-9)
    s.play('calm', 'hull_kick', s.grid('x... .... x... ....', times=32, vel=.45), level=-5)
    s.play('calm', 'buoy_major', [(0, 4, 69, .4), (64, 4, 74, .45), (96, 4, 69, .45)], level=-2)
    # combat
    snare = 'X.oo x.oo X.oo x.xx | X.oo x.oo X.x. xxxx'
    s.kit('combat', 0, 8, plate=(snare, .58), hull_kick='X... .... X... ....', skin=('x... ..x. x... ....', .5, 43))
    s.kit('combat', 8, 16, plate=(snare, .64), hull_kick='X... ..x. X... .... | X... ..x. X.x. ..x.', skin=('x..x ..x. x..x ..x.', .6, 43), chain=('..x. ..x. ..x. ..x.', .6))
    s.kit('combat', 16, 24, plate=('.... .... X... .... | .... .... X... ..oo', .7), hull_kick='X... .... ..x. ..x.', chain=('x.o. x.o. x.o. x.oo', .55), hull_tom=('X..x ..x. .... x...', .6, 41))
    s.kit('combat', 24, 32, plate=(snare, .68), hull_kick='X..x ..x. X..x ..x. | X..x ..x. X.x. x.x.', skin=('x..x ..x. x..x ..x.', .62, 43), chain=('xoxo xoxo xoxo xoxX', .6))
    for at in (6, 14, 22, 30):
        s.play('combat', 'hull_tom', s.grid('.... .... .... .... | X.X. X.xx X.xx XXXX', 41, at))
    s.play('combat', 'winch', s.bass((0, 16), 'r:.75! r:.25 r:.5 5:.5 r:.75 r:.25 o:.5 a:.5', 33, .72, .8) + s.bass((16, 32), 'r:.5! r:.5 o:.5 r:.5 5:.5 r:.5 o:.5 a:.5', 33, .74, .85))
    s.play('combat', 'stab', [(t + o, .4, m, v) for t, d, pcs, *_ in s.chords[:16] for o, v in ((1.5, .62), (3.5, .7)) for m in range(57, 70) if m % 12 in pcs], level=-2)
    s.play('combat', 'muted', s.line(A, 0, 1, .8) + s.line(A2, 8, 1, .8), level=-1, pan=-.35, hall=-9)
    s.play('combat', 'low_brass', s.line('0:2 r:1 0:1 | 0:4 | -1:2 r:1 -1:1 | 3:4 | 0:2 r:1 0:1 | 0:4 | 3:4 | 1:4', 0, -1, .75) + s.line('0:4 | 0:4 | -1:4 | 3:4 | 0:4 | -1:4 | 3:4 | 0:4', 8, -1, .75) + s.pad((16, 32), 45, 62, 3, .75))
    s.play('combat', 'horn', s.line(C, 24, 0, .9), role='lead')
    s.play('combat', 'fiddle', s.line(B, 16, 1, .75), role='lead', level=-1)
    s.play('combat', 'spicc', s.arp((16, 32), '0! 1 2 1 3! 2 1 2', .25, 57, .55), level=0)
    s.play('combat', 'surge', [(62, 2, 0, .8), (126, 2, 0, .8), (30, 2, 0, .55)])
    return s, [('calm', CALM, 1, [(0, -2), (8, -.5), (16, -1), (24, .5), (31, 0), (32, -2)]), ('combat', HOT, -2, [(0, -2), (8, -.5), (16, -1.5), (24, 1), (31, 1), (32, -2)])]


def storm():
    """The Long Haul through salt wind. E Aeolian reel in 12/8, 116 to the dotted crotchet. Fiddle."""
    s = Song('storm', 116, 32, 4, 64, 'aeolian', hall=2.2)
    s.harmony('0 | 0 | 6 | 6 | 5 | 5 | 6 | 0')
    s.harmony('2 | 6 | 3 | 0 | 2 | 6 | 4 | 4')
    s.harmony('0 | 0 | 6 | 6 | 5 | 5 | 6 | 0')
    s.harmony('5 | 6 | 0 | 0 | 5 | 6 | 3 | 4M')
    s.check()
    u = 1 / 3
    A = ('0:2! 2:1 4:2 2:1 7:3^ 6:2 4:1 | 4:2 5:1 4:3 2:3 0:3 | 6:2! 5:1 3:2 4:1 3:3 1:3 | -1:3 1:3 3:5 r:1 | '
         '5:2! 4:1 2:2 4:1 5:3 7:3^ | 9:2 8:1 7:3 4:3 2:3 | 3:1 4:1 5:1 6:3 8:3^ 6:3 | 7:9 r:3')
    B = '4:6 2:3 3:3 | 3:6 1:3 -1:3 | 3:3 5:3 7:3 5:3 | 4:9 r:3 | 6:6 4:3 2:3 | 8:6 6:3 3:3 | 8:3 6:3 4:6 | 4:2 5:1 6:2 5:1 4:3 r:3'
    D = '7:6 9:3 7:3 | 8:6 6:3 3:3 | 7:3 4:3 2:6 | 4:2 2:1 0:3 2:3 4:3 | 7:6 9:3 11:3 | 10:6 8:6 | 9:3 7:3 5:3 3:3 | 4:3 8:3 6#:3 4:3'
    thirds = ('2:2! 4:1 6:2 4:1 9:3 8:2 6:1 | 6:2 7:1 6:3 4:3 2:3 | 8:2! 7:1 5:2 6:1 5:3 3:3 | 1:3 3:3 5:5 r:1 | '
              '7:2! 6:1 4:2 6:1 7:3 9:3 | 11:2 10:1 9:3 6:3 4:3 | 5:1 6:1 7:1 8:3 10:3 8:3 | 9:9 r:3')
    retro = '5:2 6:1 4:3 1:3 0:3'
    # calm
    s.play('calm', 'fiddle', s.line(A, 0, 0, .58, u), role='lead', delay=(1, -16))
    s.play('calm', 'horn', s.line(B, 8, 0, .6, u), role='lead', level=-1)
    s.play('calm', 'fiddle', s.line(A, 16, 0, .6, u) + s.line(D, 24, 0, .66, u), role='lead')
    s.play('calm', 'cello', s.line('0:12 | 0:6 4:6 | 1:12 | 3:6 1:6 | 2:12 | 0:6 2:6 | 3:12 | 4:12', 16, -1, .5, u) + s.line('5:12 | 3:12 | 4:12 | 2:12 | 5:12 | 3:12 | 5:12 | 4:12', 24, -1, .5, u), role='counter')
    s.play('calm', 'cittern', s.arp((0, 32), '0! . 2 1 . 2 3 . 2 1 . 2', u, 52, .48), level=0)
    s.play('calm', 'dulcimer', s.arp((8, 32), '. 3 . . 4 . . 3 . . 2 .', u, 57, .4), level=-2)
    s.play('calm', 'harp_bass', s.bass((0, 32), 'r:2 5:1 a:1', 33, .58))
    s.play('calm', 'strings', s.pad((0, 32), 50, 67, 4, .42), level=0)
    s.play('calm', 'skin', s.grid('x..o.ox..o..', 43, 8, u, .4, 24), level=-5)
    s.play('calm', 'buoy', [(0, 4, 71, .45), (64, 4, 71, .45), (112, 4, 67, .4)], level=-1)
    s.play('calm', 'bowed_plate', [(28, 4, 76, .4), (60, 4, 78, .4), (124, 4, 75, .4)], level=-3)
    # combat
    s.kit('combat', 0, 8, u, skin=('X.ox.oX.ox.x', .68, 43), hull_kick='X.....X..... | X.....X..x..', chain=('x..x..x..x.o', .55))
    s.kit('combat', 8, 16, u, skin=('X..x..X..x.x', .55, 43), hull_kick='X........x..', plate=('......X..... | ......X....o', .72), chain=('x..x..x..x..', .5))
    s.kit('combat', 16, 24, u, skin=('X.ox.oX.ox.x', .68, 43), hull_kick='X.....X..... | X.....X..x..', plate=('...X..o..X.o | ...X..o..Xoo', .65), chain=('x.ox.ox.ox.o', .6))
    s.kit('combat', 24, 32, u, skin=('X.oX.oX.oX.x', .72, 43), hull_kick='X..x..X..x..', plate=('...X..o..X.o | ...X.oo..Xxx', .7), chain=('xoxxoxxoxxox', .6))
    s.play('combat', 'hull_tom', s.grid('......x..X.. | X.xX.xX.XXXX', 43, 14, u, .7) + s.grid('......x..X.. | X.xX.xX.XXXX', 43, 30, u, .7) + s.grid('......x..X.. | X.xX.xX.XXXX', 45, 6, u, .6) + s.grid('......x..X.. | X.xX.xX.XXXX', 45, 22, u, .6))
    bass = []
    for t, d, pcs, b, r, f in s.chords:          # the motif backwards wherever the tonic sits, gallop elsewhere
        if pcs[0] == 4:
            bass += s.line(retro, int(t // 4), -2, .78, u)
        else:
            lo = next(m for m in range(33, 45) if m % 12 == b)
            bass += [(t + k * u, l * u, lo + x, .72 + .1 * (k % 6 == 0)) for k, l, x in ((0, 2, 0), (2, 1, 0), (3, 2, 12), (5, 1, 0), (6, 2, 0), (8, 1, 0), (9, 2, 7), (11, 1, 0))]
    s.play('combat', 'winch', bass, gate=.9)
    s.play('combat', 'fiddle', s.line(A, 0, 1, .78, u) + s.line(A, 16, 1, .82, u), role='lead', level=0, pan=.3)
    s.play('combat', 'fiddle', s.line(thirds, 16, 0, .7, u), name='fiddle2', level=-3, pan=-.4)
    s.play('combat', 'low_brass', s.line('0:12 | 0:6 4:6 | -1:12 | -1:6 1:6 | -2:12 | 2:6 0:6 | -1:12 | 0:12', 0, -1, .68, u) + s.pad((8, 16), 45, 62, 3, .68) + s.pad((24, 32), 45, 62, 3, .78))
    s.play('combat', 'spicc', s.arp((8, 16), '0! 1 2 3! 2 1 0! 1 2 3! 2 1', u, 59, .6) + s.arp((24, 32), '0! 1 2 3! 2 1 4! 3 2 3! 2 1', u, 59, .65))
    s.play('combat', 'horn', s.line(B, 8, 0, .85, u) + s.line(D, 24, 0, .86, u), role='lead')
    s.play('combat', 'stab', [(t + o, .4, m, v) for t, d, pcs, *_ in s.chords[16:24] for o, v in ((0, .8), (2 + 2 * u, .62)) for m in range(52, 65) if m % 12 in pcs], level=-2)
    s.play('combat', 'strings', s.pad((24, 32), 64, 83, 3, .7), level=1)
    s.play('combat', 'surge', [(30, 2, 0, .6), (61, 3, 0, .8), (93, 3, 0, .6), (125, 3, 0, .8)])
    return s, [('calm', CALM, 1, [(0, -2), (8, -1), (16, 0), (24, 1), (31, 0), (32, -2)]), ('combat', HOT, -2, [(0, -1.5), (8, -1.5), (16, 0), (24, 1), (31, 1), (32, -1.5)])]


def pilings():
    """The stilt town. G Dorian waltz, 138 bpm. Concertina and knuckles on wood; a community, then a community defending itself."""
    s = Song('pilings', 138, 64, 3, 67, 'dorian', hall=1.8)
    A = '0 0 6 6 3 3 0 0 2 2 6 6 3 4 0 0'
    B = '2 2 3 3 0 0 6 6 2 2 3 3 4 4 0 0'
    for p in (A, A, B, A):
        s.harmony(p)
    s.check()
    a = '4:2^ 4:1 | 3:1 2:1 0:1 | 1:2 3:1 | 1:3 | 3:2^ 4:1 | 5:1 4:1 3:1 | 4:3 | 2:2 r:1 | 4:2^ 6:1 | 6:1 5:1 4:1 | 3:2 1:1 | 1:1 2:1 3:1 | 5:2 3:1 | 4:1 3:1 1:1 | 0:3 | 0:2 r:1'
    b = '4:1 5:1 6:1 | 9:2^ 8:1 | 7:2 5:1 | 5:3 | 4:1 2:1 0:1 | 2:2 1:1 | 3:3 | 1:2 r:1 | 4:1 5:1 6:1 | 9:2^ 8:1 | 10:2 9:1 | 7:2 5:1 | 8:2 6:1 | 4:2 3:1 | 2:1 1:1 0:1 | 0:2 r:1'
    harm = '2:2 2:1 | 1:1 0:1 -3:1 | -1:2 1:1 | -1:3 | 0:2 2:1 | 3:1 2:1 0:1 | 2:3 | 0:2 r:1 | 2:2 4:1 | 4:1 3:1 2:1 | 1:2 -1:1 | -1:1 0:1 1:1 | 3:2 0:1 | 1:1 1:1 -1:1 | -3:3 | -3:2 r:1'
    swap = '0:1 1:1 4:1 | 5:2 6:1'                      # motif with its last two notes exchanged
    # calm
    s.play('calm', 'concertina', s.line(a, 0, 0, .62) + s.line(a, 16, 0, .7) + s.line(b, 32, 0, .74) + s.line(a, 48, 0, .68), role='lead', lay=.01)
    s.play('calm', 'concertina', s.line(harm, 16, 0, .5) + s.line(harm, 48, 0, .5), name='reed2', level=-5, pan=-.35)
    s.play('calm', 'harp_bass', s.bass((0, 64), 'r:3', 31, .6, .6))
    s.play('calm', 'cittern', s.arp((0, 64), '. 0+ . 1+ .'.replace('+', '') + ' .', .5, 55, .42, .4) + s.arp((0, 64), '. . 2 . 2 .', .5, 55, .45, .4) + s.arp((0, 64), '. . 1 . 1 .', .5, 55, .42, .4), level=-1, pan=-.3)
    s.play('calm', 'dulcimer', s.arp((16, 64), '0 2 3 4 3 2', .5, 62, .4), level=-2)
    s.play('calm', 'cello', s.line('0:3 | 2:3 | 1:3 | 3:3 | 3:3 | 2:3 | 4:3 | 2:3 | 2:3 | 4:3 | 3:3 | 1:3 | 3:3 | 4:2 1:1 | 0:3 | 0:3', 48, -1, .5) + s.line('2:3 | 4:3 | 3:3 | 5:3 | 4:3 | 2:3 | 3:3 | 1:3 | 2:3 | 4:3 | 3:3 | 5:3 | 4:3 | 1:3 | 2:3 | 0:3', 32, -1, .52), role='counter')
    s.play('calm', 'strings', s.pad((16, 64), 50, 69, 4, .4), level=-2)
    s.play('calm', 'wood', s.grid('..x.x. | ..x.xo', 67, 0, .5, .5, 32) + s.grid('x..... | x.....', 60, 0, .5, .5, 32), level=1)
    s.play('calm', 'glass', s.line(swap, 14, 0, .45) + s.line(swap, 30, 0, .45) + s.line(swap, 62, 0, .4), level=-5, delay=(1.5, -8))
    s.play('calm', 'buoy', [(0, 3, 74, .4), (96, 3, 70, .45), (144, 3, 74, .4)], level=-2)
    # combat
    s.kit('combat', 0, 16, .5, hull_kick='X..... | x.....', wood=('x.x.x. | .x.x.x', .6, 67))
    s.kit('combat', 0, 16, .25, skin=('x.oxoo xxoxoo | x.oxoo x.oxxx', .58, 45))
    s.kit('combat', 16, 32, .5, hull_kick='X...x. | X..x..', plate=('..X.x. | ..X.xo', .6), wood=('x.x.x. | .x.x.x', .6, 67), chain=('x.x.x. | x.x.xX', .6))
    s.kit('combat', 16, 32, .25, skin=('x.oxoo xxoxoo | x.oxoo x.oxxx', .62, 45))
    s.kit('combat', 32, 48, .5, hull_kick='X..... | ..x...', plate=('...... | X.....', .75), chain=('x.x.x. | x.x.x.', .5))
    s.kit('combat', 48, 64, .5, hull_kick='X...x. | X..x.x', plate=('..X.x. | ..X.xx', .68), wood=('x.x.x. | .x.x.x', .65, 67), chain=('x.x.x. | x.x.xX', .62))
    s.kit('combat', 48, 64, .25, skin=('x.oxoo xxoxoo | x.oxoo x.oxxx', .66, 45))
    tom = 'X..x..X..x.. | X.X.X.XxXxXX'
    for at in (14, 30, 46, 62):
        s.play('combat', 'hull_tom', s.grid(tom, 43, at, .25, .75))
    s.play('combat', 'hull_tom', s.grid('X..x.. | .x..x.', 40, 32, .5, .7, 8), level=0)
    s.play('combat', 'winch', s.bass((0, 32), 'r:1! r:.5 5:.5 r:.5 a:.5', 31, .72) + s.bass((32, 48), 'r:.5! r:.5 o:.5 r:.5 5:.5 a:.5', 31, .75) + s.bass((48, 64), 'r:1! r:.5 5:.5 o:.5 a:.5', 31, .75))
    s.play('combat', 'spicc', s.arp((0, 32), '0! 2 1 2 3! 2 1 2 3! 2 1 2', .25, 62, .5) + s.arp((48, 64), '0! 2 1 2 3! 2 4 2 3! 2 1 2', .25, 62, .6))
    s.play('combat', 'low_brass', s.pad((0, 32), 43, 60, 3, .62, .9) + s.pad((48, 64), 43, 60, 3, .72, .9))
    s.play('combat', 'horn', s.line(a, 16, -1, .74) + s.line(a, 48, 0, .86), role='lead')
    s.play('combat', 'fiddle', s.line(b, 32, 0, .84), role='lead')
    s.play('combat', 'choir_oh', s.pad((32, 48), 55, 72, 4, .7), level=2)
    s.play('combat', 'stab', [(t + o, .35, m, v) for t, d, pcs, *_ in s.chords[32:48] for o, v in ((0, .75), (1.5, .6)) for m in range(50, 63) if m % 12 in pcs], level=-3)
    s.play('combat', 'surge', [(45, 3, 0, .6), (93, 3, 0, .8), (141, 3, 0, .8), (189, 3, 0, .7)])
    return s, [('calm', CALM, 2, [(0, -3), (16, -1), (32, 0), (48, .5), (62, -1.5), (64, -3)]), ('combat', HOT, -2, [(0, -2.5), (16, -1), (32, -.5), (47, 0), (48, 1), (63, 1), (64, -2.5)])]


def night():
    """Glasswater. B Phrygian, 72 bpm. Struck lamp-glass over a held breath; the motif keeps losing its last note."""
    s = Song('night', 72, 24, 4, 71, 'phrygian', hall=4.2, bright=.8, balance=.45)
    s.harmony('0.5 | 0 | 1 | 0 | 0 | 6 | 1 | 0')
    s.harmony('3 | 3 | 1 | 1.7 | 5 | 6 | 1 | 1')
    s.harmony('0.5 | 0 | 1 | 0 | 3 | 1 | 0.5 | 0.5')
    s.check()
    A = '0:1.5 1:.5 4:2 | 6:2 r:2 | r:1 5:1 3:1 1:1 | 0:3 r:1 | 4:1.5 5:.5 4:2 | 6:1 5:1 3:2 | 5:1.5 4:.5 3:1 1:1 | 4:2 r:2'
    C = '0:1.5 1:.5 4:2 | 6:2 r:2 | r:1 8:1 5:2 | 7:2 4:1 r:1 | 3:1.5 4:.5 5:2 | 5:1 3:1 1:2 | 0:1 1:1 4:2 | 6:1 r:3'
    B = '3:3 4:1 | 5:2 4:1 3:1 | 1:3 3:1 | 5:3 r:1 | 5:1.5 4:.5 2:2 | 1:2 3:2 | 5:2 3:1 1:1 | 1:3 r:1'
    s.play('calm', 'glass', s.line(A, 0, 0, .62) + s.line(C, 16, 0, .6), role='lead', delay=(1.5, -9), human=.012)
    s.play('calm', 'cello', s.line(B, 8, -1, .6), role='lead', level=1)
    s.play('calm', 'glass', s.line('r:2.5 4:1.5 | r:4 | r:4 | r:1.5 5:2.5 | r:4 | r:2.5 3:1.5 | r:4 | r:4', 8, 1, .35), name='glass_far', level=-7, pan=-.6, hall=-3, delay=(.75, -6))
    s.play('calm', 'bowed_plate', [(6, 6, 78, .5), (22, 6, 74, .45), (38, 8, 76, .5), (54, 8, 79, .4), (70, 6, 78, .5), (86, 8, 73, .45)], level=2)
    s.play('calm', 'strings', s.pad((0, 24), 47, 66, 4, .38), level=0)
    s.play('calm', 'sub', [(b * 4 + o, .9, next(m for m in range(33, 45) if m % 12 == s.chords[b][3]), v) for b in range(24) for o, v in ((0, .75), (1.5, .5))], level=2)
    s.play('calm', 'skin', [(b * 4 + o, .5, 38, v) for b in range(24) for o, v in ((0, .5), (1.5, .32))], level=-3)
    s.play('calm', 'wood', s.grid('..o. ..o. ..o. .oo. | ..o. ..o. ..o. ..x.', 79, 0, .25, .42, 12), level=-4, pan=.5)
    s.play('calm', 'cittern_let', s.arp((8, 24), '0 . . 2 . . 1 . . 3 . . 2 . . .', .25, 47, .42), level=-1)
    s.play('calm', 'groan', [(14, 5, 35, .5), (46, 6, 36, .55), (80, 6, 35, .5)], level=0)
    s.play('calm', 'buoy', [(0, 4, 66, .3), (64, 4, 66, .3)], level=-5, hall=-3)
    # combat: the alarm is up
    s.play('combat', 'winch', s.bass((0, 24), 'r:.25! r:.25 r:.25 r:.25 o:.25 r:.25 r:.25 r:.25 r:.25! r:.25 r:.25 r:.25 5:.25 r:.25 a:.25 r:.25', 33, .62, .8), level=0)
    s.play('combat', 'spicc', s.arp((0, 8), '0! 0 1 0 0 2! 0 1 0! 0 1 0 2 1 0 1', .25, 59, .5) + s.arp((8, 24), '0! 1 2 0 1! 2 0 1 2! 0 1 2 3! 2 1 0', .25, 59, .58))
    s.play('combat', 'tremolo', s.pad((0, 8), 59, 74, 3, .55) + s.pad((16, 24), 62, 79, 3, .65), level=1)
    s.kit('combat', 0, 8, hull_kick='X..x .... .... .... | X..x .... .... ..x.', chain=('x.oo x.oo x.oo x.ox', .5))
    s.kit('combat', 8, 16, hull_kick='X..x ..x. ..x. .... | X..x ..x. x.x. ...x', plate=('.... .... X... ...o | .... ..o. X... .oxx', .7), chain=('x.xx x.xx x.xx xXxx', .55))
    s.kit('combat', 16, 24, hull_kick='X..x ..x. X..x ..x.', plate=('.... X... .... X..o | .... X... ..o. X.xx', .7), chain=('xoxx xoxx xoxx xXxx', .6), hull_tom=('x..x ..x. ..x. ....', .5, 40))
    s.play('combat', 'anvil', s.grid('.... .... .... ..x. | .... .... .... x...', 66, 0, .25, .55, 12), level=-1)
    s.play('combat', 'muted', [(b * 4 + o, d, 71 + 12 * 0 + k, v) for b in (2, 6, 10, 14, 18, 21) for o, d, k, v in ((0, 1, 1, .7), (1, 1, 0, .62), (2, 1, 1, .7), (3, 1, 0, .6))], level=-3, hall=-6)
    s.play('combat', 'low_brass', s.line('0:4 | 0:2 4:2 | 1:4 | 0:4 | 0:4 | -1:4 | 1:4 | 0:4', 0, -2, .72) + s.pad((8, 24), 42, 59, 3, .74))
    s.play('combat', 'horn', s.line(B, 8, 0, .82), role='lead')
    s.play('combat', 'horn', s.line(C, 16, 0, .8), role='lead')
    s.play('combat', 'hull_tom', s.grid('.... .... .... .... | .... .... X.xX .XXX', 43, 6, .25, .7) + s.grid('.... .... .... .... | .... .... X.xX .XXX', 43, 14, .25, .7) + s.grid('.... .... .... .... | .... .... X.xX .XXX', 41, 22, .25, .75))
    s.play('combat', 'surge', [(30, 2, 0, .8), (62, 2, 0, .8), (94, 2, 0, .7)])
    return s, [('calm', CALM - 1, 2, [(0, 1), (7, 2), (8.2, -2), (12, -1), (15, 0), (16.5, 1), (23, 1.5), (24, 1)]), ('combat', HOT, -2, [(0, -2), (8, 0), (16, 1), (23, 1), (24, -2)])]


def thermals():
    """Petrel country. D Mixolydian, 126 bpm, grouped 3+3+2. Wooden whistle on rising air."""
    s = Song('thermals', 126, 40, 4, 62, 'mixolydian', hall=3.0, bright=1.2)
    A, B, C = '0 6/0 3/0 0 0 6 3 3.s2', '5 3 0 6 5 3 6 6', '3 3 0 0 6 3 4 4.7'
    for p in (A, B, A, C, B):
        s.harmony(p)
    s.check()
    a = '4:3 5:.5 6:.5 | 6:1 5:.5 4:.5 3:2 | 5:1.5^ 4:.5 3:1 1:1 | 0:3 r:1 | 0:.5 1:.5 2:1 4:2 | 6:1.5 8:.5^ 6:1 3:1 | 5:3 4:.5 3:.5 | 4:3 r:1'
    b = '7:1.5 8:.5 9:2^ | 10:1 9:.5 8:.5 7:2 | 9:1.5^ 8:.5 7:1 4:1 | 8:3 r:1 | 7:1.5 8:.5 9:1^ 11:1 | 10:1.5 9:.5 7:2 | 8:1 6:1 8:1 10:1 | 8:3 r:1'
    c = '3:1.5 4:.5 7:2 | 9:1 10:1 7:2 | 9:1.5^ 8:.5 7:1 4:1 | 4:3 r:1 | 6:1.5 7:.5 8:2 | 7:1^ 5:1 3:2 | 4:1 6:1 8:2 | 8:1 6:.5 5:.5 4:1 r:1'
    s.play('calm', 'whistle', s.line(a, 0, 1, .6) + s.line(b, 8, 1, .66) + s.line(c, 24, 1, .64) + s.line(b, 32, 1, .7), role='lead', delay=(.75, -15))
    s.play('calm', 'concertina', s.line(a, 16, 0, .62), role='lead', level=-1)
    s.play('calm', 'cittern_let', s.arp((0, 40), '0! 2 3 1! 2 4 2! 3', .5, 50, .5), level=2)
    s.play('calm', 'dulcimer', s.arp((8, 40), '4! . 2 4 . 3 . 2 4! . 3 5 . 4 . 3', .25, 62, .42), level=-1)
    s.play('calm', 'harp_bass', s.bass((0, 40), 'r:1.5! o:1.5 5:1', 33, .58))
    s.play('calm', 'strings', s.pad((0, 40), 54, 74, 4, .45), level=1)
    s.play('calm', 'horn', s.line('r:4 | 1:4 | 3:4 | 4:4 | 4:4 | 3:4 | 3:4 | 1:2 r:2', 16, 0, .45) + s.line('5:4 | 3:4 | 4:4 | 3:4 | 2:4 | 0:4 | 1:4 | 1:3 r:1', 32, 0, .5), level=-4, role='counter')
    s.play('calm', 'chain', s.grid('o.x. o.x. o.x. o.xo', times=32, bar=8, vel=.45), level=0)
    s.play('calm', 'skin', s.grid('x... ..o. ..x. .... ', 45, 8, .25, .4, 32), level=-5)
    s.play('calm', 'buoy_major', [(0, 4, 74, .4), (64, 4, 74, .4), (96, 4, 79, .4)], level=-2)
    # combat
    s.kit('combat', 0, 8, hull_kick='X..x ..X. .... ....', chain=('xoxo xoxo xoxo xoxX', .5), plate=('.... .... .... .... | .... .... .... X..o', .55))
    s.kit('combat', 8, 16, hull_kick='X..x ..X. ..x. ..x. | X..x ..X. ..x. x...', plate='.... X..o .... X..o | .... X..o .o.. X.xo', chain=('xoxo xoxo xoxo xoxX', .58))
    s.kit('combat', 16, 24, hull_tom=('X..x ..X. ..x. ..x. | X..x ..X. ..x. x.x.', .62, 43), chain=('x..x ..x. x..x ..x.', .5), skin=('x..x ..x. x..x ..xx', .5, 48))
    s.kit('combat', 24, 32, hull_kick='X... .... ..X. ..x.', plate=('.... .... X... ...o', .74), chain=('xoxo xoxo xoxo xoxo', .5))
    s.kit('combat', 32, 40, hull_kick='X..x ..X. ..x. ..x. | X..x ..X. x.x. x.x.', plate='.... X..o .... X..o | .... X..o .o.. X.xx', chain=('xoxx xoxx xoxx xoxX', .62))
    s.play('combat', 'winch', s.bass((0, 40), 'r:.75! r:.75 o:.5 r:.5 5:.5 r:.5 a:.5', 33, .74, .9))
    s.play('combat', 'spicc', s.arp((0, 40), '0! 1 2 1! 2 3 2! 1', .25, 62, .55) , level=1)
    s.play('combat', 'cittern', s.arp((8, 40), '0! 1 2 0! 1 2 3! 2', .5, 50, .6) + s.arp((8, 40), '2! 3 3 2! 3 3 4! 3', .5, 50, .55), level=0, pan=-.45)
    s.play('combat', 'low_brass', s.pad((0, 24), 45, 62, 3, .66) + s.pad((24, 40), 45, 62, 3, .78))
    s.play('combat', 'stab', [(t + o, .4, m, v) for t, d, pcs, *_ in s.chords[24:32] for o, v in ((0, .8), (1.5, .65), (3, .7)) for m in range(57, 70) if m % 12 in pcs], level=-2)
    s.play('combat', 'horn', s.line(b, 8, 0, .84) + s.line(c, 24, 0, .84) + s.line(b, 32, 0, .88), role='lead')
    s.play('combat', 'strings', s.pad((16, 40), 66, 86, 3, .65), level=1)
    for at in (6, 14, 22, 30, 38):
        s.play('combat', 'hull_tom', s.grid('.... .... .... ..x. | x..x ..x. X.xx X.XX', 45, at, .25, .7) + s.grid('.... .... .... .... | .... X... .... ..X.', 40, at, .25, .7))
    s.play('combat', 'surge', [(30, 2, 0, .7), (62, 2, 0, .6), (94, 2, 0, .8), (126, 2, 0, .8), (158, 2, 0, .6)])
    return s, [('calm', CALM, 1, [(0, -2), (8, 0), (16, -1.5), (24, 0), (32, 1), (39, 0), (40, -2)]), ('combat', HOT, -2, [(0, -2), (8, 0), (15, .5), (16, -2), (24, -.5), (32, 1), (39, 1), (40, -2)])]


def marrow():
    """Old Marrow. C Phrygian in five, 100 bpm. The machine is the rhythm section; contrabass brass is the machine's voice."""
    s = Song('marrow', 100, 24, 5, 48, 'phrygian', hall=2.4, bright=.9, balance=.45)
    s.harmony('0.5 | 0 | 1 | 0 | 0 | 0 | 5 | 1')
    s.harmony('3 | 3 | 1 | 1 | 0 | 0 | 1 | 5/1')
    s.harmony('0 | 6m | 5 | 1 | 0 | 6m | 5 | 1')
    s.check()
    A = '0:3 1:2 | 4:5 | 3:3 1:2 | 0:4 r:1 | 0:3 0:1 1:1 | 4:3 2:2 | 5:3 2:2 | 3:3 1:2'
    B = '7:3 8:1 7:1 | 5:3 3:2 | 8:3 7:1 5:1 | 3:4 r:1 | 4:3 2:2 | 0:4 r:1 | 1:3 3:2 | 5:4 r:1'
    C = '7:3 4:2 | 8:3 6:2 | 7:3 5:2 | 3:3 5:2 | 4:3 7:2 | 6:3 3:2 | 5:3 2:2 | 1:3 3:2'
    grind = '0:.5! 0:.5 1:.5 0:.5 4:.5 0:.5 0:.5! 1:.5 0:.5 -1:.5'
    # calm: idling
    s.play('calm', 'low_brass', s.line(A, 0, 0, .62), role='lead', level=2)
    s.play('calm', 'cello', s.line(B, 8, 0, .62), role='lead', level=2)
    s.play('calm', 'horn', s.line(C, 16, 0, .58), role='lead', level=-2)
    s.play('calm', 'wood', s.grid('x.o.x.o.x. | x.o.x.oox.', 55, 0, .5, .55, 12) + s.grid('......x... | ......x...', 62, 0, .5, .5, 12), level=1)
    s.play('calm', 'harp_bass', [(b * 5 + o, .8, next(m for m in range(36, 48) if m % 12 == s.chords[b][3]) + k, v) for b in range(24) for o, k, v in ((0, 0, .7), (1.5, 0, .5), (3, 0, .62), (4, 7, .5))])
    s.play('calm', 'anvil', s.grid('......x... | ..........', 60, 0, .5, .45, 12), level=-2)
    s.play('calm', 'groan', [(b * 5, 4, 36 if b % 8 < 6 else 37, .55) for b in range(1, 24, 3)], level=2)
    s.play('calm', 'strings', s.pad((0, 24), 48, 67, 4, .42), level=0)
    s.play('calm', 'skin', s.grid('x.....x... | x..o..x...', 38, 0, .5, .5, 12), level=-3)
    s.play('calm', 'chain_long', [(b * 5 + 4, 1, 0, .5) for b in range(1, 24, 2)], level=0)
    s.play('calm', 'bowed_plate', [(35, 5, 79, .4), (75, 5, 80, .4), (115, 5, 77, .4)], level=-2)
    s.play('calm', 'cittern', s.arp((8, 24), '0! . 1 . 2 . 3! . 2 .', .5, 55, .45), level=-3)
    # combat: working
    s.kit('combat', 0, 8, hull_kick='X..x ..X. .... ..x. ....', chain=('x... x... x... x... x.x.', .5))
    s.kit('combat', 8, 16, hull_kick='X..x ..X. ..X. ..x. x... | X..x ..X. ..X. ..x. x.xx', plate='.... X... .... X... ..oo | .... X... .... X... .oxx', chain=('x.x. x.x. x.x. x.x. x.xx', .58))
    s.kit('combat', 16, 24, hull_kick='X..x X.X. ..X. ..x. x.x.', plate=('.... X..o .... X..o ..Xo | .... X..o .... X..o .Xxx', .74), chain=('xoxo xoxo xoxo xoxo xoxX', .62))
    s.play('combat', 'anvil', s.grid('X... .... ..X. .... x... | X... .... ..X. .... ....', 60, 0, .25, .7, 12) + s.grid('.... .... .... .... ..x. | .... x... .... .... ..x.', 67, 0, .25, .55, 12), level=3)
    s.play('combat', 'hull_tom', s.grid('x..x ..x. X.x. ..x. X.x.', 40, 0, .25, .66, 24) + s.grid('.... .... .... ..x. ...x', 47, 0, .25, .6, 24), level=1)
    gb = []
    for b in range(24):
        gb += [(t, d, m + (s.chords[b][3] - 0) % 12 - 12 * (s.chords[b][3] >= 8), v) for t, d, m, v in s.line(grind, b, -1, .74) if True]
    # keep the grinder inside each chord: shifted copies are snapped to the mode
    sc = [(s.root + x) % 12 for x in s.mode]
    gb = [(t, d, m if m % 12 in sc else m - 1, v) for t, d, m, v in gb]
    s.play('combat', 'winch', gb, gate=.85)
    s.play('combat', 'low_brass', s.line(A, 0, 0, .85) + s.line(C, 16, 0, .9), role='lead', level=3)
    s.play('combat', 'stab', [(b * 5 + o, .45, m, v) for b in range(8, 24) for o, v in ((0, .85), (1.5, .6), (3, .75)) for m in range(48, 61) if m % 12 in s.chords[b][2]], level=0)
    s.play('combat', 'tremolo', s.pad((0, 8), 60, 77, 3, .6) + s.pad((16, 24), 60, 79, 4, .7), level=1)
    s.play('combat', 'spicc', s.arp((8, 24), '0! 1 0 2 1! 0 2! 1 0 2', .5, 60, .6), level=0)
    s.play('combat', 'horn', s.line(B, 8, 0, .86) + s.line(C, 16, 1, .84), role='lead')
    s.play('combat', 'choir_oh', s.pad((16, 24), 55, 72, 4, .75), level=1)
    s.play('combat', 'groan', [(b * 5 + 2.5, 2, 36, .7) for b in range(3, 24, 4)], level=3)
    s.play('combat', 'surge', [(37, 3, 0, .8), (77, 3, 0, .8), (117, 3, 0, .7)])
    return s, [('calm', CALM, 0, [(0, -2), (8, -.5), (16, .5), (23, 0), (24, -2)]), ('combat', HOT, -2, [(0, -2), (8, -.5), (16, 1), (23, 1), (24, -2)])]


def flood():
    """High Ground. E Aeolian, 140 bpm. Strings; the bass climbs a full octave, one step every two bars, and so does the tune."""
    s = Song('flood', 140, 40, 4, 64, 'aeolian', hall=2.6, bright=1.1)
    s.harmony('0 0 6/1 6/1 2 2 3 3 4 4 5 5 6 6 0 0')
    s.harmony('5 6 0 0 5 6 2 2 5 6 0 2 3 3 4M 4M')
    s.harmony('0 5 2 6 0 5 3 4M')
    s.check()
    A = ('0:1.5 1:.5 4:2 | 4:3 r:1 | 1:1.5 3:.5 6:2 | 6:3 r:1 | 2:1.5 3:.5 6:2 | 6:2 4:1 r:1 | 3:1.5 4:.5 7:2 | 7:3 r:1 | '
         '4:1.5 5:.5 8:2 | 8:3 r:1 | 5:1.5 6:.5 9:2 | 9:3 r:1 | 6:1.5 7:.5 10:2 | 10:3 r:1 | 7:1.5 8:.5 11:2 | 11:3 r:1')
    B = ('9:1.5 7:.5 5:2 | 8:1.5 6:.5 8:2 | 7:1 8:1 9:2 | 9:1 8:1 7:2 | 9:1.5 10:.5 12:2 | 10:1.5 8:.5 6:2 | 11:1.5 9:.5 6:2 | 6:1 7:1 9:2 | '
         '9:1.5 7:.5 5:2 | 8:1.5 10:.5 10:2 | 11:3 9:1 | 9:1 8:.5 7:.5 6:2 | 7:1.5 8:.5 9:1 10:1 | 10:2 9:1 7:1 | 8:3 9:.5 8:.5 | 6#:2 8:2')
    C = '7:4 | 9:4 | 11:4 | 10:4 | 11:1.5 9:.5 7:2 | 9:1.5 7:.5 5:2 | 7:1.5 5:.5 3:2 | 4:2 6#:2'
    s.play('calm', 'cello', s.line(A, 0, -1, .6), role='lead', level=2)
    s.play('calm', 'whistle', s.line(B, 16, 0, .58), role='lead')
    s.play('calm', 'fiddle', s.line(B, 16, -1, .45), level=-6)
    s.play('calm', 'cello', s.line(C, 32, -1, .6))
    s.play('calm', 'whistle', s.line(C, 32, 0, .55), role='lead')
    s.play('calm', 'dulcimer', s.arp((0, 40), '0! 2 3 1! 3 2 4! 3', .5, 57, .48), level=2)
    s.play('calm', 'cittern', s.arp((8, 40), '0! . 2 1 . 2 0! . 3 . 2 . 1 . 2 .', .25, 52, .45), level=-1)
    s.play('calm', 'harp_bass', s.bass((0, 40), 'r:1.5! r:1.5 o:1', 33, .6))
    s.play('calm', 'strings', s.pad((0, 40), 52, 71, 4, .46), level=1)
    s.play('calm', 'skin', s.grid('x..o ..x. ..o. x...', 43, 0, .25, .45, 40), level=-3)
    s.play('calm', 'chain', s.grid('..x. ..x. ..x. ..xo', times=40, vel=.42), level=-1)
    s.play('calm', 'buoy', [(b * 8, 4, 71, .34 + .03 * b) for b in range(8)] + [(128, 4, 76, .5)], level=-1)
    # combat
    s.kit('combat', 0, 8, hull_kick='X... .... X... ....', chain=('x.o. x.o. x.o. x.oo', .5))
    s.kit('combat', 8, 16, hull_kick='X..x ..x. X... ..x.', plate=('.... X... .... X..o', .62), chain=('xoxo xoxo xoxo xoxX', .56))
    s.kit('combat', 16, 32, hull_kick='X..x ..x. X..x ..x. | X..x ..x. X..x x.x.', plate='.... X... .... X..o | .... X..o ..o. X.xx', chain=('xoxo xoxo xoxo xoxX', .62))
    s.kit('combat', 32, 40, hull_kick='X... ..x. ..x. ....', plate=('.... .... X... ..oo', .8), chain=('x.x. x.x. x.x. x.xx', .6), anvil=('X... .... .... ....', .6, 64))
    s.play('combat', 'hull_tom', s.grid('X..x ..x. ..x. ..x.', 41, 16, .25, .62, 16) + s.grid('.... .... .... .... | X.xx X.xx X.XX XXXX', 43, 14, .25, .75) + s.grid('.... .... .... .... | X.xx X.xx X.XX XXXX', 43, 30, .25, .75) + s.grid('.... .... .... .... | X.xx X.xx X.XX XXXX', 43, 38, .25, .75))
    s.play('combat', 'spicc', s.arp((0, 16), '0! 1 2 0! 1 2 3! 2 0! 1 2 0! 1 2 3! 2', .25, 59, .56) + s.arp((16, 40), '2! 1 0 2! 1 0 3! 1 2! 1 0 2! 1 0 4! 3', .25, 59, .64), level=3)
    s.play('combat', 'winch', s.bass((0, 40), 'r:.5! r:.25 r:.25 r:.5 o:.5 r:.5! r:.25 r:.25 5:.5 a:.5', 33, .74, .85))
    s.play('combat', 'low_brass', s.pad((0, 16), 43, 59, 3, .66) + s.pad((16, 40), 45, 62, 3, .8))
    s.play('combat', 'horn', s.line(A, 0, 0, .8), role='lead')
    s.play('combat', 'strings', s.line(B, 16, 1 - 1, .85) + s.line(C, 32, 0, .85), name='strings_lead', level=7, role='lead')
    s.play('combat', 'horn', s.line(B, 16, -1, .82), name='horn_low', level=-2, pan=-.25)
    s.play('combat', 'choir_ah', s.pad((16, 40), 59, 77, 4, .72), level=1)
    s.play('combat', 'stab', [(t + o, .4, m, v) for t, d, pcs, *_ in s.chords[32:40] for o, v in ((0, .85), (1.5, .7), (3, .75)) for m in range(52, 65) if m % 12 in pcs], level=-1)
    s.play('combat', 'surge', [(b * 8 + 6, 2, 0, .35 + .06 * b) for b in range(8)] + [(125, 3, 0, .9), (157, 3, 0, .7)])
    return s, [('calm', CALM, 1, [(0, -4), (16, 0), (24, .5), (32, 1), (39, 0), (40, -4)]), ('combat', HOT, -2, [(0, -4), (8, -2), (15, -.5), (16, .5), (32, 1), (39, 1), (40, -4)])]


def finale():
    """Ebbfall. D Aeolian with raised-sixth daylight, 132 bpm. Everyone. The motif climbs past its last note and will not fall."""
    s = Song('finale', 132, 48, 4, 62, 'aeolian', hall=3.0)
    A, B = '0 0 5 6 0 0 5 6', '2 6 0 3M 2 6 5 4M'
    C, D = '3 3 0 0 5 5 4M 4M', '5 6 0 0 5 6 4M 4M'
    for p in (A, B, A, C, B, D):
        s.harmony(p)
    s.check()
    a = '0:1.5 1:.5 4:2 | 6:2 7:2 | 9:1.5 8:.5 7:2 | 8:1.5 7:.5 6:2 | 0:1.5 1:.5 4:2 | 6:1 7:1 9:2 | 9:1 8:1 7:1 5:1 | 6:1 8:1 10:1 8:1'
    b = '9:1.5 10:.5 11:2 | 10:1.5 8:.5 6:2 | 7:1.5 8:.5 9:2 | 10:2 7:1 5#:1 | 9:1.5 10:.5 11:2 | 13:1 11:1 10:2 | 12:1.5 11:.5 9:2 | 8:3 r:1'
    c = '3:.75! 3:.25 3:1 5:1 7:1 | 7:1.5 5:.5 3:2 | 4:.75! 4:.25 4:1 2:1 0:1 | 2:1 1:1 0:2 | 5:.75! 5:.25 5:1 7:1 9:1 | 9:1.5 7:.5 5:2 | 8:.75! 8:.25 8:1 6#:1 4:1 | 4:1 6#:1 8:2'
    d = '7:2 9:2 | 8:2 10:2 | 9:2 11:2 | 11:1 10:.5 9:.5 7:2 | 12:2 9:2 | 10:2 8:2 | 8:1 9:1 8:1 6#:1 | 4:3 r:1'
    s.play('calm', 'horn', s.line(a, 0, 0, .58), role='lead')
    s.play('calm', 'fiddle', s.line(b, 8, 0, .6), role='lead')
    s.play('calm', 'concertina', s.line(a, 16, 0, .62), role='lead')
    s.play('calm', 'cello', s.line(c, 24, -1, .66), role='lead', level=2)
    s.play('calm', 'horn', s.line(b, 32, 0, .62), role='lead')
    s.play('calm', 'fiddle', s.line(d, 40, 0, .6), role='lead')
    s.play('calm', 'cittern', s.arp((0, 48), '0! 2 1 2 3! 2 1 2', .5, 50, .48), level=0)
    s.play('calm', 'dulcimer', s.arp((8, 48), '3! . 2 . 4 . 3 . 5! . 4 . 3 . 2 .', .25, 57, .42), level=-1)
    s.play('calm', 'harp_bass', s.bass((0, 48), 'r:1.5! r:.5 5:1 a:1', 33, .62))
    s.play('calm', 'strings', s.pad((0, 48), 50, 70, 4, .46), level=1)
    s.play('calm', 'choir', s.pad((16, 24), 57, 74, 4, .5) + s.pad((32, 48), 57, 74, 4, .55), level=0)
    s.play('calm', 'skin', s.grid('x..x ..x. x... ..x. ', 43, 0, .25, .45, 48), level=-3)
    s.play('calm', 'hull_tom', s.grid('x... .... .... ....', 38, 0, .25, .5, 48), level=-4)
    s.play('calm', 'buoy', [(b * 32, 4, 74, .5) for b in range(6)] + [(176, 4, 69, .4)], level=-1)
    # combat
    s.kit('combat', 0, 8, hull_kick='X... ..X. .... ..x.', chain=('xoxx xoxx xoxx xoxX', .52))
    s.kit('combat', 0, 8, hull_tom=('x..x ..x. x..x ..x.', .58, 41))
    s.kit('combat', 8, 16, hull_kick='X..x ..X. x..x ..x. | X..x ..X. x..x x.xx', plate='.... X..o .... X.oo | .... X..o ..o. X.xx', chain=('xoxx xoxx xoxx xoxX', .6))
    s.kit('combat', 16, 24, hull_kick='X... .... ..X. ....', plate=('.... .... X... ...o', .76), chain=('x.x. x.x. x.x. x.xx', .55))
    s.kit('combat', 24, 32, hull_kick='X..x ..X. X..x ..X.', plate=('.... .... .... X...', .7), chain=('xoxo xoxo xoxo xoxX', .58))
    s.kit('combat', 32, 48, hull_kick='X..x ..X. x..x ..x. | X..x ..X. x..x x.xx', plate=('.... X..o .... X.oo | .... X..o ..o. X.xx', .76), chain=('xoxx xoxx xoxx xoxX', .64))
    s.play('combat', 'hull_tom', s.grid('x..x ..x. X..x ..x.', 40, 24, .25, .68, 8) + s.grid('..x. .x.. ..x. .x.x', 47, 24, .25, .6, 8), level=1)
    for at in (6, 14, 22, 30, 38, 46):
        s.play('combat', 'hull_tom', s.grid('.... .... .... .... | X.x. X.xx XxXx XXXX', 43, at, .25, .74))
    s.play('combat', 'anvil', s.grid('X... .... .... ....', 62, 8, .25, .6, 8) + s.grid('X... .... .... ....', 62, 32, .25, .65, 16), level=0)
    s.play('combat', 'winch', s.bass((0, 24), 'r:.25! r:.25 r:.5 o:.5 r:.5 r:.25! r:.25 r:.5 5:.5 a:.5', 33, .74, .88) + s.bass((24, 32), 'r:.75! r:.25 r:.5 r:.5 r:.75! r:.25 5:.5 a:.5', 33, .8, .88) + s.bass((32, 48), 'r:.25! r:.25 r:.5 o:.5 r:.5 r:.25! r:.25 o:.5 5:.5 a:.5', 33, .78, .88))
    s.play('combat', 'spicc', s.arp((0, 24), '0! 2 1 2 3! 2 1 2', .25, 62, .58) + s.arp((24, 48), '0! 2 1 3 2! 4 3 2', .25, 62, .64), level=1)
    s.play('combat', 'low_brass', s.pad((0, 24), 45, 62, 3, .72) + s.line(c, 24, -1, .95) + s.pad((32, 48), 45, 62, 3, .82), level=2)
    s.play('combat', 'horn', s.line(a, 0, 0, .86) + s.line(b, 8, 0, .88) + s.line(a, 16, 0, .88) + s.line(b, 32, 0, .92) + s.line(d, 40, 0, .9), role='lead')
    s.play('combat', 'muted', s.line('r:2 7:.75! 5:.25 3:1 | r:4 | r:2 4:.75! 2:.25 0:1 | r:4 | r:2 9:.75! 7:.25 5:1 | r:4 | r:2 8:.75! 6#:.25 4:1 | r:4', 24, 0, .84), level=0, pan=.4)
    s.play('combat', 'choir_ah', s.pad((8, 16), 57, 76, 4, .7) + s.pad((32, 48), 57, 77, 4, .8), level=3)
    s.play('combat', 'strings', s.line(b, 32, 1, .8) + s.line(d, 40, 1, .8) + s.pad((16, 24), 65, 84, 3, .65), name='strings_hi', level=2)
    s.play('combat', 'stab', [(t + o, .4, m, v) for i, (t, d_, pcs, *_) in enumerate(s.chords) if 24 <= i < 48 for o, v in ((0, .85), (1.5, .65), (2.5, .65)) for m in range(50, 63) if m % 12 in pcs], level=-2)
    s.play('combat', 'surge', [(b * 32 + 29, 3, 0, .8) for b in range(6)])
    return s, [('calm', CALM + .5, 1, [(0, -2.5), (8, -1), (16, 0), (24, -.5), (32, .5), (40, 1), (47, 0), (48, -2.5)]), ('combat', HOT + .5, -2, [(0, -2), (8, 0), (15, .5), (16, -1.5), (24, -.5), (31, 0), (32, 1), (47, 1.5), (48, -2)])]


def title():
    """Before anything happens. D Dorian, 60 bpm. Bowed steel, a bell that has lost its channel, one horn."""
    s = Song('title', 60, 24, 4, 62, 'dorian', hall=4.5, balance=.5)
    s.harmony('0.5 | 0 | 6/0 | 0 | 2 | 3 | 4 | 0')
    s.harmony('0 | 6 | 3 | 0 | 2 | 6 | 4 | 4.7')
    s.harmony('2 | 3 | 0 | 0 | 2 | 6 | 3/0 | 0.5')
    s.check()
    A = '0:3 1:1 | 4:4 | 3:2 1:2 | 0:4'
    H = '4:2 2:1 3:1 | 3:2 5:2 | 4:3 1:1 | 0:3 r:1'
    B = '0:1.5 1:.5 2:1^ 4:1 | 3:2 1:2 | 3:1 5:1 7:1.5 5:.5 | 4:3 r:1 | 6:1.5 5:.5 4:1^ 2:1 | 3:1 4:1 3:1 1:1 | 1:3 3:1 | 4:3 r:1'
    C = '4:1.5 5:.5 6:2 | 7:2 5:2 | 4:3 2:1 | 0:2 r:2 | 2:1.5 3:.5 4:2 | 6:2 4:1 3:1 | 5:3 3:1 | 0:3 r:1'
    s.play('main', 'bowed_plate', s.line(A, 0, 1, .7), role='lead', level=6)
    s.play('main', 'bowed_plate', [(32, 7, 81, .45), (62, 8, 78 - 1, .45), (80, 8, 86, .4)], name='plate_far', level=0)
    s.play('main', 'horn', s.line(H, 4, 0, .62), role='lead')
    s.play('main', 'concertina', s.line(B, 8, 0, .6), role='lead', lay=.012)
    s.play('main', 'horn', s.line(C, 16, 0, .72), role='lead')
    s.play('main', 'fiddle', s.line(C, 16, 1, .6), level=-5, hall=-6)
    s.play('main', 'low_brass', [(t, d, next(m for m in range(38, 50) if m % 12 == b), .55) for t, d, _, b, _, _ in s.chords[:8]] + s.pad((16, 24), 43, 60, 3, .68), level=0)
    s.play('main', 'strings', s.pad((4, 24), 50, 70, 4, .46), level=2)
    s.play('main', 'choir', s.pad((16, 24), 57, 74, 4, .55), level=1)
    s.play('main', 'cittern_let', s.arp((8, 24), '0! . 2 . 3 . 4 . 3 . 2 . 1 . 2 .', .25, 50, .48), level=2)
    s.play('main', 'cello', s.line('2:4 | 1:4 | 3:4 | 2:4 | 4:4 | 3:4 | 3:4 | 1:4', 8, -1, .5), role='counter')
    s.play('main', 'harp_bass', s.bass((8, 24), 'r:2.5 5:.5 o:1', 33, .55))
    s.play('main', 'sub', [(t, d * .95, next(m for m in range(33, 45) if m % 12 == b), .6) for t, d, _, b, _, _ in s.chords], level=0)
    s.play('main', 'buoy', [(2.5, 4, 69, .55), (10.5, 4, 69, .45), (28, 4, 74, .4), (32, 4, 69, .5), (48, 4, 69, .4), (64, 4, 74, .6), (80, 4, 69, .5), (92, 4, 69, .45)], level=3)
    s.play('main', 'groan', [(12, 5, 38, .5), (44, 5, 36, .4), (88, 6, 38, .5)], level=0)
    s.play('main', 'hull_tom', [(b * 4, 1, 38, .5) for b in range(16, 24)] + [(b * 4 + 2.5, 1, 38, .35) for b in range(16, 24)], level=-2, hall=-9)
    s.play('main', 'surge', [(60, 4, 0, .6)], level=-2)
    return s, [('main', -17.5, 2, [(0, -1.5), (4, -1), (7.5, .5), (8.2, -2), (12, -1), (16, .5), (21, .5), (24, -1.5)])]


def garage():
    """The Constancy's car deck after hours. G Mixolydian, 100 bpm, swung. Cittern leads; someone keeps time with a spanner."""
    s = Song('garage', 100, 32, 4, 55, 'mixolydian', hall=1.4, bright=1.1)
    s.harmony('0 | 6 | 3 | 0 | 0 | 6 | 3 | 4')
    s.harmony('0 | 6 | 3 | 0 | 5 | 3 | 6 | 0')
    s.harmony('3 | 0 | 6 | 3 | 3 | 0 | 1 | 4')
    s.harmony('0 | 6 | 3 | 0 | 5 | 3 | 6 | 0')
    s.check()
    A = '0:1 1:.5 2:.5 4:1 2:1 | 3:1 1:1 -1:2 | 3:1 4:.5 5:.5 7:1 5:1 | 4:3 r:1 | 7:1! 6:.5 5:.5 4:1 2:1 | 3:1 4:.5 3:.5 1:2 | 3:1 2:.5 1:.5 0:1 3:1 | 1:2 4:1 r:1'
    A2 = '0:1 1:.5 2:.5 4:1 2:1 | 3:1 1:1 -1:2 | 3:1 4:.5 5:.5 7:1 5:1 | 4:3 r:1 | 5:1.5! 4:.5 2:2 | 3:1 5:1 7:2 | 6:1 5:.5 4:.5 3:1 1:1 | 0:3 r:1'
    B = '7:1.5 8:.5 7:1^ 5:1 | 4:1 5:.5 4:.5 2:2 | 3:1.5 4:.5 3:1^ 1:1 | 3:1 4:1 5:2 | 7:1.5 8:.5 7:1^ 5:1 | 4:1 2:1 4:2 | 5:1 3:1 1:2 | 4:1 3:.5 2:.5 1:1 r:1'
    T = '2:1 3:.5 4:.5 6:1 4:1 | 5:1 3:1 1:2 | 5:1 6:.5 7:.5 9:1 7:1 | 6:3 r:1 | 7:1.5 6:.5 4:2 | 5:1 7:1 9:2 | 8:1 7:.5 6:.5 5:1 3:1 | 2:3 r:1'
    sw = .07
    s.play('main', 'cittern', s.line(A, 0, 1, .72) + s.line(A2, 8, 1, .74) + s.line(A2, 24, 1, .76), role='lead', level=4, swing=sw, pan=-.1, hall=-15)
    s.play('main', 'concertina', s.line(T, 8, 0, .48), level=-6, swing=sw, pan=.3)
    s.play('main', 'concertina', s.line(B, 16, 1, .66), name='reed_lead', role='lead', swing=sw, lay=.01)
    s.play('main', 'concertina', s.line(T, 24, 0, .55), level=-4, swing=sw, pan=.3)
    s.play('main', 'whistle', s.line(A2, 24, 2, .5), level=-5, swing=sw)
    s.play('main', 'harp_bass', s.bass((0, 16), 'r:1! 5:1 o:1 a:1', 31, .62, .75) + s.bass((16, 24), 'r:1.5! 5:.5 o:1 a:1', 31, .64, .8) + s.bass((24, 32), 'r:1! 5:1 o:1 a:1', 31, .64, .75), swing=sw)
    hum = '0:.5 1:.5 r:.5 6:1 5:.5 r:1'      # the motif, misremembered
    s.play('main', 'cello', s.line(hum, 3, 0, .42) + s.line(hum, 11, 0, .42) + s.line(hum, 31, 0, .42), level=-3)
    s.play('main', 'cittern', s.arp((0, 32), '. . 1 . . . 1 .', .5, 55, .45, .28) + s.arp((0, 32), '. . 2 . . . 2 .', .5, 55, .45, .28) + s.arp((0, 32), '. . 3 . . . 3 .', .5, 55, .42, .28), name='chop', level=-3, swing=sw, pan=.45)
    s.play('main', 'dulcimer', s.arp((16, 32), '0 2 4 3 1 3 4 2', .5, 62, .42), level=-2, swing=sw)
    s.play('main', 'strings', s.pad((16, 32), 50, 69, 4, .4), level=-2)
    s.play('main', 'skin', s.grid('x... .... x.o. ....', 43, 4, .25, .55, 28), level=-1, swing=sw)
    s.play('main', 'wood', s.grid('.... x... .... x..o', 72, 0, .25, .55, 32), level=1, swing=sw)
    s.play('main', 'chain', s.grid('x.o. x.oo x.o. x.oo', times=28, bar=4, vel=.5), level=1, swing=sw)
    s.play('main', 'anvil', s.grid('.... .... .... .... | .... .... .... ..x.', 79, 4, .25, .32, 14), level=-5, hall=-12)
    s.play('main', 'buoy_major', [(0, 4, 79, .35), (64, 4, 72, .35), (96, 4, 79, .35)], level=-4)
    return s, [('main', -18.0, 2, [(0, -1.5), (8, -.5), (16, 0), (24, .5), (31, 0), (32, -1.5)])]


def ending():
    """The water comes home. D, 76 bpm, through-composed. The motif is heard whole for the first time, then answered."""
    s = Song('ending', 76, 42, 4, 62, 'mixolydian', loop=False, tail=7.0, hall=3.8, bright=1.05)
    s.harmony('0.5 | 0.5 | 0.5 | 6/0 |')                                              # 0  alone
    s.harmony('0m | 6 | 3 | 0m | 2m:0.0001 2m:3.9999 | 6 | 3 | 4M'.replace('2m:0.0001 2m:3.9999', '6/4'))  # 4  remembering the flats
    s.harmony('0 | 6:1 3:3 | 0 | 4.s4:2 4M:2 | 0 | 6:1 3:3 | 0:2 4M:2 | 0')           # 12 whole, and answered
    s.harmony('3 | 0 | 4M | 5 | 3 | 0 | 1 | 4M')                                      # 20 everyone
    s.harmony('0 | 6:1 3:3 | 0 | 4.s4:2 4M:2 | 0 | 6:1 3:3 | 0:2 4M:2 | 0')           # 28 the whole sea
    s.harmony('3/0 | 0 | 3/0 | 0 | 0 | 0')                                            # 36 afloat
    s.check()
    T = '0:1.5 1:.5 4:2 | 6:1 5:3'
    intro = '0:1.5 1:.5 4:2 | r:4 | 0:1.5 1:.5 4:2 | 6:3 r:1'
    verse = '0:1 0:.5 1:.5 2b:1 4:1 | 3:1.5 2b:.5 1:2 | 3:1 5:1^ 6:.5 5:.5 3:1 | 4:3 r:1 | 4:1 3:.5 4:.5 6:1^ 4:1 | 6:1.5 5:.5 4:1 3:1 | 3:1.5^ 4:.5 5:1 4:1 | 4:2 1:1 r:1'
    whole = T + ' | 4:1.5 3:.5 2:2 | 1:1 3:1 4:1 1:1 | ' + T + ' | 4:1 3:.5 2:.5 3:1 1:1 | 0:3 r:1'
    chorus = '5:1.5^ 4:.5 3:1 5:1 | 4:2 2:2 | 4:1 6#:1 8:2 | 9:1.5^ 8:.5 7:2 | 10:1.5^ 9:.5 7:1 5:1 | 9:1 7:1 4:2 | 3:1 4:1 5:1.5^ 4:.5 | 4:3 r:1'
    s.play('main', 'cittern_let', s.line(intro, 0, 0, .62), name='alone', role='lead', level=5, pan=0, human=.014)
    s.play('main', 'bowed_plate', [(1.5, 6, 74, .4), (6, 6, 69, .42), (10.5, 6.5, 81, .36)], name='air', level=-4, hall=-2)   # the room he is playing in
    s.play('main', 'cello', [(4, 4.5, 50, .34), (8, 4.5, 50, .4), (12, 4.2, 48, .46)], name='breath', level=-5)
    s.play('main', 'concertina', s.line(verse, 4, 0, .6), role='lead', lay=.012)
    s.play('main', 'cittern_let', s.arp((4, 20), '0! . 2 . 3 . 4 . 3 . 2 . 1 . 2 .', .25, 50, .46) + s.arp((20, 40), '0! . 2 3 4 . 3 2 4! . 3 2 1 . 2 3', .25, 50, .52), level=2)
    s.play('main', 'cello', s.line('r:4 | r:4 | r:4 | 2b:2 4:2 | 3:4 | 3:4 | 5:4 | 4:4', 4, -1, .5) + s.line('4:4 | 3:1 5:3 | 4:4 | 3:2 1:2 | 2:4 | 3:1 5:3 | 4:2 1:2 | 2:4', 12, -1, .55) + s.line('5:4 | 2:4 | 1:4 | 0:4 | 5:4 | 4:4 | 3:4 | 1:4', 20, -1, .6), level=1, role='counter')
    s.play('main', 'horn', s.line(whole, 12, 0, .72) + s.line(chorus, 20, 0, .76) + s.line(whole, 28, 0, .88), role='lead')
    s.play('main', 'fiddle', s.line(chorus, 20, 1, .7) + s.line(whole, 28, 1, .8), level=-2, role='lead')
    s.play('main', 'whistle', s.line(whole, 28, 1, .7), level=-3)
    s.play('main', 'harp_bass', s.bass((4, 12), 'r:2.5 5:.5 o:1', 33, .55) + s.bass((12, 36), 'r:1.5! 5:.5 o:1 a:1', 33, .62))
    s.play('main', 'sub', [(t, d * .95, next(m for m in range(33, 45) if m % 12 == b), .6) for t, d, _, b, _, _ in s.chords if t >= 48 and t < 160], level=0)
    s.play('main', 'strings', s.pad((4, 12), 50, 69, 4, .42) + s.pad((12, 20), 54, 74, 4, .52) + s.pad((20, 36), 55, 78, 5, .68) + s.pad((36, 42), 54, 74, 4, .45), level=4)
    s.play('main', 'low_brass', s.pad((20, 28), 45, 62, 3, .66) + s.pad((28, 36), 45, 62, 4, .8) + s.pad((36, 40), 45, 62, 3, .45), level=1)
    s.play('main', 'choir_ah', s.pad((20, 28), 57, 76, 4, .6) + s.pad((28, 36), 57, 78, 4, .8) + s.pad((36, 41), 57, 74, 4, .42), level=2)
    s.play('main', 'dulcimer', s.arp((12, 36), '4! 3 2 3 5 3 2 3', .5, 62, .46), level=0)
    s.play('main', 'hull_kick', s.grid('X... .... ..x. ....', 48, 20, .25, .65, 8) + s.grid('X... ..x. ..x. ....', 48, 28, .25, .75, 8), level=-1)
    s.play('main', 'plate', s.grid('.... x... .... x..o', 60, 20, .25, .55, 8) + s.grid('.... X... .... X.oo', 60, 28, .25, .6, 8), level=-3)
    s.play('main', 'hull_tom', s.grid('x... ..x. .... x...', 41, 12, .25, .5, 8) + s.grid('.... .... .... .... | X... x.x. X.xx XXXX', 43, 26, .25, .7) + s.grid('.... .... .... .... | X... x.x. X.xx XXXX', 43, 18, .25, .6), level=0)
    s.play('main', 'chain', s.grid('x.o. x.o. x.o. x.oo', times=16, bar=20, vel=.5), level=1)
    peal = [(bar * 4 + o, 4, m, v) for bar in range(28, 36) for o, m, v in ((0, 74, .7), (2, 69, .55))]
    s.play('main', 'buoy_major', [(0, 4, 74, .5), (8, 4, 74, .4), (48, 4, 74, .6), (80, 4, 79, .6)] + peal, level=3)
    s.play('main', 'buoy_major', s.line('0:1.5 1:.5 4:2 | 6:1 5:3 | r:4 | r:4 | 7:4', 36, 1, .55), name='last_bell', level=4, role='lead', hall=-5)
    s.play('main', 'cittern_let', s.line('r:4 | r:4 | 0:1.5 1:.5 4:2 | 6:1 5:3 | 7:4 | r:4', 36, 0, .5), name='last_string', level=3, pan=0, human=.014)
    s.play('main', 'surge', [(76, 4, 0, .7), (108, 4, 0, .9)], level=2)
    return s, [('main', -16.5, 1, [(0, -2), (4, -4), (12, -2.5), (20, -.5), (27, 0), (28, 2), (35, 2), (37, -3), (42, -5)])]


TRACKS = dict(title=title, garage=garage, flats=flats, causeway=causeway, storm=storm, pilings=pilings, night=night,
              thermals=thermals, marrow=marrow, flood=flood, finale=finale, ending=ending)
