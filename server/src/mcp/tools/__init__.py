"""The tools themselves. One tool is a question somebody asks.

Never a route: twelve routes turned into twelve tools is a model chaining six
calls to answer one question, and getting three of them wrong.

Three rules every tool here holds to:

- **Facts already worded.** « 12,5 heures », never `hours: 12.5`. A model
  handed a number writes the sentence itself, and writes it wrong.
- **What is unknown is said.** An absent field is a field a model fills in.
- **No identifier a human would not use**, beyond the codes `find_usage_case`
  hands over for the other tools to consume.
"""
