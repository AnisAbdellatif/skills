#set page(width: 6cm, height: 5cm, margin: 0.5cm)

#let hatch = tiling(
  size: (10pt, 10pt),
  line(start: (0pt, 10pt), end: (10pt, 0pt), stroke: 0.8pt + navy),
)

#curve(
  fill: hatch,
  stroke: 1.2pt + navy,
  curve.move((0cm, 3cm)),
  curve.line((2.5cm, 0cm)),
  curve.line((5cm, 3cm)),
  curve.close(),
)
