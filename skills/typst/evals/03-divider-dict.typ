#set page(paper: "a4", margin: 2cm)

#let scores = (ann: 92, bo: 74, kai: 85)
#let passing = scores.filter(v => v >= 80).map(v => str(v) + "%")

= Passing
#for (name, pct) in passing [
  - #name: #pct
]

#divider()

= Steps
#for i in range(1, 3, inclusive: true) [
  + Step #i
]
