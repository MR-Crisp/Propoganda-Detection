# Propaganda Detection Tool

A web app that identifies the persuasion techniques used in a meme, screenshot or piece of text. For each technique it finds, it will show a confidence score and a plain-English definition, and where possible the words that influenced the result.

The tool is neutral by design: it names techniques only, and never judges truth or political side.

This is a final-year project for BSc Computer Science and AI at Queen Mary University of London.

## Project details

- **Data:** [SemEval-2021 Task 6](https://github.com/di-dimitrov/SEMEVAL-2021-task6-corpus), about 950 English memes labelled with 22 techniques. The project targets the 15 most common.
- **Synthetic data:** about 500 AI-generated memes, used for training only (203 made so far, see below).
- **Model:** frozen SigLIP 2 image and text features, feeding an ensemble of two fusion models (concatenation and cross-attention).
- **Evaluation:** 5-fold cross-validation and a single final test run, compared against simple baselines and published results.
- **App:** FastAPI backend, React frontend, EasyOCR for reading text from images, and Docker. Uploaded images will never be stored.

## Synthetic memes

To give the model more training examples, especially for the rarer techniques, I have created a synthetic meme set.

- **How they are made:** Claude writes each caption, its technique labels and a description of the picture. Canva generates a text-free picture from that description. `src/synthetic.py` then lays the caption out on the picture and saves a 720x720 JPEG (the median size of the real memes).
- **Size:** 203 memes so far, using all 15 target techniques, about 2.7 techniques per meme.
- **Topics:** a wide range, including politics, elections, war, revolution, empire, advertising, news media, social media, schools, cults, sport, health, climate, technology and the economy, in modern and historical styles.
- **Looks like real memes:** each meme gets one of five layouts copied from the real dataset (classic top/bottom caption, tweet-style white caption bar, poster strip, speech bubble and quote card), plus things real memes pick up from sharing, such as page watermarks, phone status bars and low-quality re-saves. This stops the model learning to spot synthetic memes by their style instead of their techniques.
- **Neutral and safe:** all people, parties, countries and brands are invented, never real public figures.
- **Format:** labels are stored in `data/synthetic/synthetic_set.txt`, in the same JSON format as the SemEval file, plus the picture prompt and the layout used.
- **Use:** synthetic memes are added to the training folds only, never to validation or test, and results will be reported with and without them. A random 50 will be hand-checked to report label accuracy.

The images and labels are not committed to the repository.

## Progress

Done:

- [x] Project plan: data, model, evaluation and app design
- [x] Downloaded the training set (687 labelled memes)
- [x] Created the dataset notebook
- [x] Synthetic meme set: 203 memes across all 15 techniques, with varied real-meme layouts

To do:

- [ ] Clean the data and create the cross-validation splits
- [ ] Baseline models
- [ ] Synthetic memes: two-panel layouts, reach about 500, hand-check 50 labels
- [ ] Train and evaluate the fusion models and ensemble
- [ ] OCR and explanations
- [ ] API, web app and deployment
