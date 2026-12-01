#set page(paper: "a4", margin: 2cm)

#let raw-json = "{\"title\": \"Checks\", \"items\": [\"compile\", \"html\", \"eval\"]}"
#let data = json(bytes(raw-json))

= #data.title
#for item in data.items [
  - #item
]
#metadata(data.items.len()) <items>
