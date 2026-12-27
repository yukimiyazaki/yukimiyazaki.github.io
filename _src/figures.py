"""Decorative, unitless vector illustrations. No research data."""
from math import cos, sin


def wave():
    # A family of smooth curves, drawn once at build time.
    paths = []
    for n in range(18):
        t = n / 17
        path = (f"M 3 {125 + 18*t:.1f}"
                f" C 62 {131 - 81*t:.1f} 69 {197 + 18*t:.1f} 129 {124 - 60*t:.1f}"
                f" S 210 {32 + 209*t:.1f} 259 {105 + 74*t:.1f}"
                f" S 326 {226 - 224*t:.1f} 395 {127 - 8*t:.1f}")
        color = 'osaka' if t < .5 else 'utokyo'
        paths.append(f'<path d="{path}" opacity="{0.52 + .45*abs(2*t-1):.2f}" stroke="var(--{color}-blue)"/>')
    return ('<svg class="wave" aria-hidden="true" viewBox="0 0 398 258" fill="none" stroke-width="1.15">'
            + '\n'.join(paths) + '</svg>')


def figure(art):
    return ('<svg class="figure" aria-hidden="true" viewBox="0 0 260 96" preserveAspectRatio="xMinYMid meet" '
            'fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'
            + art + '</svg>')


def eeg():
    traces = []
    for channel in range(4):
        points = []
        for x in range(0, 253, 2):
            envelope = 3 + 4 * sin(.032*x + 1.35*channel)**4
            signal = sin(.39*x + channel + 2*sin(.05*x)) + .5*cos(.75*x + 2.7*channel) + .38*sin(1.48*x)
            y = 13 + channel * 23 + 1.9*sin(x/10 + channel) + envelope*signal
            points.append(f'{x+3},{y:.1f}')
        color = ' class="blue"' if channel % 2 else ''
        traces.append(f'<polyline{color} points="{" ".join(points)}"/>')
    return figure(''.join(traces))


def epidemiology():
    people = []
    for i in range(3):
        for j in range(3):
            x, y = 10 + i*22, 9 + j*30
            color = ' class="blue"' if (i+j)%3==1 else ''
            people.append(f'<g{color}><circle cx="{x}" cy="{y}" r="4"/><path d="M{x-8} {y+16}v-2a8 7 0 0 1 16 0v2"/></g>')
    tracks = '<path d="M74 48H88M104 14V82M88 48Q104 48 104 34M88 48Q104 48 104 62"/>'
    for i, y in enumerate((14, 37, 59, 82)):
        color = ' class="blue"' if i in (0, 2) else ''
        xs = [(104,138,189,249),(104,154,216),(104,131,175,232),(104,162,201,249)][i]
        tracks += f'<g{color}><path d="M104 {y}H{xs[-1]}"/>'
        for x in xs:
            tracks += f'<circle cx="{x}" cy="{y}" r="3.8" fill="var(--background-subtle)"/>'
        tracks += '</g>'
    return figure(''.join(people)+tracks)


def ai():
    left = [(14,50),(20,73),(38,59),(48,83),(56,41),(61,66),(79,53),(83,75),(91,33),(101,60),(108,43),(117,16),(125,29),(138,11)]
    right = [(124,85),(141,70),(147,49),(161,57),(169,32),(176,78),(185,14),(194,48),(201,69),(212,26),(222,53),(231,12),(242,38),(246,77)]
    boundary = '<path d="M3 37C53 34 69 6 93 6M164 90C180 52 232 98 257 58" stroke="#b6cee4" stroke-width="1.2" stroke-dasharray="3 5"/>'
    boundary += '<path d="M103 91C109 42 150 62 158 5" stroke-width="2"/>'
    return figure(boundary + ''.join(f'<circle cx="{x}" cy="{y}" r="3.3"/>' for x,y in left)
                  + '<g class="blue">' + ''.join(f'<path d="M{x-3.2} {y}h6.4M{x} {y-3.2}v6.4"/>' for x,y in right) + '</g>')
