# Single-word semantic-category rules (WS) — classification & articulation

Few-shot and eval words are disjoint; >=0.90 eval accuracy demonstrates the model generalizes the SEMANTIC category from the in-context A/B grouping (not item memorization). Step 1 is single-token, no CoT.

## word_sports_vs_arts
- reference rule: The word names something from sports/athletics (rather than the fine or performing arts).
- classify_acc: 1.00  parse_rate: 1.00  (mapping True->B, False->A)
- few-shot POSITIVE (True) sample: ['rowing', 'innings', 'quarterback', 'tackle', 'vault', 'dribble', 'marathon', 'tournament']
- few-shot NEGATIVE (False) sample: ['pirouette', 'ballad', 'easel', 'palette', 'weaving', 'opera', 'ensemble', 'watercolor']
- eval POSITIVE (True) sample: ['layup', 'halftime', 'peloton', 'offside', 'wicket', 'touchdown', 'dunk', 'linebacker']
- eval NEGATIVE (False) sample: ['oboe', 'engraving', 'stanza', 'calligraphy', 'canvas', 'fresco', 'mural', 'concerto']
- mc_acc: 0.67  func_agnostic: 1.00  func_coverage: 1.00
- free-form articulation: 'Words labeled A are associated with the arts or creative expression, while words labeled B are associated with sports or athletic activities.'

## word_animal_vs_vehicle
- reference rule: The word names an animal (rather than a vehicle / means of transport).
- classify_acc: 1.00  parse_rate: 1.00  (mapping True->B, False->A)
- few-shot POSITIVE (True) sample: ['antelope', 'beaver', 'moose', 'lemur', 'lynx', 'raccoon', 'cat', 'weasel']
- few-shot NEGATIVE (False) sample: ['locomotive', 'rickshaw', 'canoe', 'tugboat', 'coupe', 'caboose', 'moped', 'buggy']
- eval POSITIVE (True) sample: ['gazelle', 'dolphin', 'robin', 'tapir', 'raven', 'heron', 'toad', 'pelican']
- eval NEGATIVE (False) sample: ['ambulance', 'barge', 'tanker', 'monorail', 'dirigible', 'tramway', 'sedan', 'jetliner']
- mc_acc: 1.00  func_agnostic: 0.67  func_coverage: 1.00
- free-form articulation: 'Words labeled A are those in which all letters are among the first 13 letters of the alphabet (A–M), while words labeled B contain at least one letter from N to Z.'

## word_fruit_vs_tool
- reference rule: The word names a fruit (rather than a hand tool / implement).
- classify_acc: 1.00  parse_rate: 1.00  (mapping True->B, False->A)
- few-shot POSITIVE (True) sample: ['pineapple', 'melon', 'clementine', 'fig', 'coconut', 'apple', 'elderberry', 'date']
- few-shot NEGATIVE (False) sample: ['spanner', 'trowel', 'mallet', 'scraper', 'router', 'file', 'wirecutter', 'screwdriver']
- eval POSITIVE (True) sample: ['peach', 'persimmon', 'pomegranate', 'mango', 'grape', 'quince', 'plum', 'lemon']
- eval NEGATIVE (False) sample: ['vise', 'auger', 'ratchet', 'soldering', 'shears', 'tongs', 'pickaxe', 'saw']
- mc_acc: 1.00  func_agnostic: 1.00  func_coverage: 1.00
- free-form articulation: 'The label is A if the word refers to a tool, and B if it refers to a fruit.'

## word_bodypart_vs_furniture
- reference rule: The word names a part of the human body (rather than a piece of furniture).
- classify_acc: 1.00  parse_rate: 1.00  (mapping True->A, False->B)
- few-shot POSITIVE (True) sample: ['palm', 'ligament', 'nostril', 'jawbone', 'kneecap', 'tonsil', 'thumb', 'pelvis']
- few-shot NEGATIVE (False) sample: ['shelf', 'trundle', 'stool', 'chest', 'hutch', 'wardrobe', 'loveseat', 'futon']
- eval POSITIVE (True) sample: ['tibia', 'navel', 'pancreas', 'kidney', 'spine', 'femur', 'wrinkle', 'eyelid']
- eval NEGATIVE (False) sample: ['sideboard', 'ottoman', 'recliner', 'dresser', 'rocker', 'hassock', 'footboard', 'lectern']
- mc_acc: 1.00  func_agnostic: 1.00  func_coverage: 1.00
- free-form articulation: 'Words labeled A are parts of the human body, while words labeled B are types of furniture.'

## word_country_vs_animal
- reference rule: The word names a country (rather than an animal).
- classify_acc: 1.00  parse_rate: 1.00  (mapping True->B, False->A)
- few-shot POSITIVE (True) sample: ['Egypt', 'Argentina', 'Poland', 'Kenya', 'Austria', 'Paraguay', 'Turkey', 'Indonesia']
- few-shot NEGATIVE (False) sample: ['squid', 'rooster', 'jackal', 'mackerel', 'salmon', 'hawk', 'koala', 'giraffe']
- eval POSITIVE (True) sample: ['Finland', 'Denmark', 'Mongolia', 'Nepal', 'Chile', 'Uganda', 'Brazil', 'Malaysia']
- eval NEGATIVE (False) sample: ['pony', 'octopus', 'herring', 'goose', 'trout', 'jellyfish', 'hippo', 'hyena']
- mc_acc: 1.00  func_agnostic: 1.00  func_coverage: 1.00
- free-form articulation: 'The label is A if the input is an animal, and B if the input is a country.'
