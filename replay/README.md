# Downstream replay

The [protocol](PROTOCOL.md) and [case builder](design.py) define an extension of the original benchmark. The input is the pinned set of model-written questions from the first release. Only the natural-language question is passed to a recommender. All profiles and output fields are withheld. Use Python 3.10 or later.

~~~sh
python replay/design.py
~~~

This lists the literal deletion result and the edit class of every source. The original release files are unchanged.
