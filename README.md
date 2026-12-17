# Propaganda Detection Tool

A web app that identifies the persuasion techniques used in a meme, screenshot or piece of text. For each technique it finds, it will show a confidence score and a plain-English definition, and where possible the words that influenced the result.

The tool is neutral by design: it names techniques only, and never judges truth or political side.

This is a final-year project for BSc Computer Science and AI at Queen Mary University of London.

## Project details

- **Data:** [SemEval-2021 Task 6](https://github.com/di-dimitrov/SEMEVAL-2021-task6-corpus), about 950 English memes labelled with 22 techniques. The project targets the 15 most common.
- **Synthetic data:** about 500 AI-generated memes, used for training only.
- **Model:** frozen SigLIP 2 image and text features, feeding an ensemble of two fusion models (concatenation and cross-attention).
- **Evaluation:** 5-fold cross-validation and a single final test run, compared against simple baselines and published results.
- **App:** FastAPI backend, React frontend, EasyOCR for reading text from images, and Docker. Uploaded images will never be stored.

## Progress

Done:

- [x] Project plan: data, model, evaluation and app design
- [x] Downloaded the training set (687 labelled memes)
- [x] Created the dataset notebook

To do:

- [ ] Clean the data and create the cross-validation splits
- [ ] Baseline models
- [ ] Synthetic memes
- [ ] Train and evaluate the fusion models and ensemble
- [ ] OCR and explanations
- [ ] API, web app and deployment
