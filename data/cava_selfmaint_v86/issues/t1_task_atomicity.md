# TagClassifier.__init__ deep-copies caller examples

`TagClassifier.__init__` in `src/atomzero/tag_classifier.py` stores the
caller-supplied `examples` dict by reference (`self.examples = examples`).
Mutating the caller's dict or any nested example list after construction
silently changes the classifier's training data and later `fit()` centroids.
This is the same constructor-alias class of defect fixed for the registry
constructors in v44.

In `TagClassifier.__init__`, replace only the `self.examples = examples`
statement with a deep copy of `examples` (for example import `deepcopy` from
`copy` and assign `self.examples = deepcopy(examples)`). Keep the `threshold`
argument and the `idf`/`centroids` initialization and `fit`/`predict_tags`
behavior unchanged.
