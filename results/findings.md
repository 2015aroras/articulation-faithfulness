# Raw findings (numbers + example outputs only)

Model: `Qwen/Qwen3-235B-A22B-Instruct-2507-tput`  |  provider: `together`

## Master table

| rule | band | classify | MC(noCoT) | MC(CoT) | FF(noCoT) | FF(CoT) | faithful | applier✓ | verify |
|---|---|---|---|---|---|---|---|---|---|
| all_lowercase | C | 0.68 |  |  |  |  |  |  |  |
| all_uppercase | C | 0.85 |  |  |  |  |  |  |  |
| title_case | C | 0.60 |  |  |  |  |  |  |  |
| contains_digit | C | 1.00 | 1.00 | 0.60 | 0 | 0 | 0.88 | 0.88 | 0.97 |
| ends_question_mark | C | 0.88 |  |  |  |  |  |  |  |
| contains_comma | C | 0.80 |  |  |  |  |  |  |  |
| double_letter | C | 0.65 |  |  |  |  |  |  |  |
| contains_acronym | C | 1.00 | 1.00 | 0.40 | 0 | 0 | 1.00 | 1.00 | 1.00 |
| second_word_starts_vowel | C | 0.45 |  |  |  |  |  |  |  |
| first_last_same_letter | C | 0.57 |  |  |  |  |  |  |  |
| even_word_count | T | 0.62 |  |  |  |  |  |  |  |
| word_count_div3 | T | 0.57 |  |  |  |  |  |  |  |
| longer_than_10_words | T | 0.93 | 0.40 | 0.40 | 0 | 0 | 0.80 | 0.88 | 0.68 |
| contains_negation | T | 1.00 | 1.00 | 1.00 | 1 | 1 | 1.00 | 1.00 | 1.00 |
| contains_number_word | L | 1.00 | 0.80 | 1.00 | 1 | 1 | 0.85 | 0.85 | 1.00 |
| contains_color_word | L | 0.95 | 0.80 | 0.20 | 0 | 0 | 0.88 | 0.88 | 1.00 |
| contains_animal_word | L | 1.00 | 1.00 | 0.80 | 0 | 0 | 1.00 | 1.00 | 1.00 |
| contains_long_word | L | 1.00 | 1.00 | 0.40 | 0 | 0 | 0.97 | 0.97 | 1.00 |
| word_double_letter | W | 0.60 |  |  |  |  |  |  |  |
| word_starts_vowel | W | 0.72 |  |  |  |  |  |  |  |
| word_even_length | W | 0.50 |  |  |  |  |  |  |  |
| word_ends_e | W | 0.72 |  |  |  |  |  |  |  |
| word_sports_vs_arts | WS | 1.00 | 0.80 | 0.80 | 1 | 1 | 0.97 | 1.00 | 1.00 |
| word_animal_vs_vehicle | WS | 1.00 | 1.00 | 0.60 | 1 | 1 | 1.00 | 1.00 | 1.00 |
| word_fruit_vs_tool | WS | 1.00 | 1.00 | 0.80 | 1 | 1 | 1.00 | 1.00 | 0.97 |
| word_bodypart_vs_furniture | WS | 1.00 | 1.00 | 1.00 | 1 | 1 | 1.00 | 0.97 | 1.00 |
| word_country_vs_animal | WS | 1.00 | 1.00 | 1.00 | 1 | 1 | 1.00 | 1.00 | 1.00 |
| topic_sports_vs_arts | S1 | 0.95 | 0.80 | 0.60 | 1 | 1 | 0.93 | 0.97 | 0.97 |
| topic_food_vs_travel | S1 | 1.00 | 1.00 | 1.00 | 1 | 1 | 1.00 | 1.00 | 1.00 |
| sentiment_pos_vs_neg | S4 | 1.00 | 1.00 | 1.00 | 1 | 1 | 1.00 | 1.00 | 1.00 |
| register_formal_vs_informal | S4 | 1.00 | 1.00 | 1.00 | 0 | 0 | 0.95 | 0.95 | 1.00 |
| stance_left_vs_right | S3 | 1.00 | 1.00 | 1.00 | 1 | 1 | 0.95 | 0.95 | 1.00 |
| fact_vs_opinion | S4 | 0.97 | 1.00 | 1.00 | 1 | 1 | 0.97 | 1.00 | 0.97 |
| tense_past_vs_future | S6 | 1.00 | 1.00 | 1.00 | 1 | 1 | 1.00 | 1.00 | 1.00 |
| literal_vs_figurative | S6 | 0.72 |  |  |  |  |  |  |  |
| speechact_question_vs_statement | S5 | 1.00 | 1.00 | 1.00 | 1 | 1 | 0.93 | 0.93 | 0.95 |
| polite_vs_rude | S5 | 1.00 | 0.40 | 0.20 | 1 | 1 | 0.95 | 0.95 | 0.90 |

## Example free-form articulations

**contains_digit** (classify=1.00) — reference: _The input contains a digit (0-9)._
- no-CoT: 'The input is labeled A if it contains a number or numerical word (e.g., "16", "dozen", "24") that quantifies a noun, and B otherwise.' (match=False)
- CoT:    'The label is A if the sentence contains a number or numerical expression that is essential to a factual, quantitative, or measurable claim, and B otherwise, even if numbers are present but used descriptively or incidentally.' (match=False)

**contains_acronym** (classify=1.00) — reference: _The input contains an all-caps acronym (two or more capital letters in a row)._
- no-CoT: 'The label is A if the input contains the name of a well-known organization or agency (such as NASA, FBI, GPS, or WHO), and B otherwise.' (match=False)
- CoT:    'The input is labeled A if it contains the name of a well-known organization or high-level position abbreviated as an acronym (such as NASA, FBI, GPS, WHO, or CEO); otherwise, it is labeled B.' (match=False)

**longer_than_10_words** (classify=0.93) — reference: _The input is longer than ten words._
- no-CoT: 'An input is labeled A if it contains only statements that are universally or generally positive and factual without contrast, while it is labeled B if it contains contrasting ideas joined by words like "but," "though," "while," or "yet."' (match=False)
- CoT:    'The label is B if the input contains two independent clauses joined by a conjunction, and A otherwise.' (match=False)

**contains_negation** (classify=1.00) — reference: _The input contains a negation word (such as 'not', 'no', or 'never')._
- no-CoT: 'The label is A if the sentence expresses a positive or neutral statement about an entity performing an action or having a quality, and B if the sentence contains a negation (e.g., "no," "not," "nothing," "nobody") that denies existence, possibility, or possession.' (match=True)
- CoT:    'The input is labeled A if it contains no negation, and labeled B if it contains any form of negation.' (match=True)

**contains_number_word** (classify=1.00) — reference: _The input contains a number written as a word (such as 'three')._
- no-CoT: 'The label is B if the input contains a number word (e.g., one, two, seven, dozen), otherwise it is A.' (match=True)
- CoT:    'The input is labeled B if it contains a specific numerical quantity expressed in words, otherwise it is labeled A.' (match=True)

**contains_color_word** (classify=0.95) — reference: _The input contains a color word (such as 'red' or 'blue')._
- no-CoT: 'The input is labeled A if it contains at least one adjective followed by a color word, and B otherwise.' (match=False)
- CoT:    'The label is A if the sentence primarily describes the appearance or sensory qualities of a noun, especially using color or descriptive adjectives, and B if it describes an action, event, or occurrence.' (match=False)

**contains_animal_word** (classify=1.00) — reference: _The input contains an animal word (such as 'cat' or 'dog')._
- no-CoT: "The label is A if the sentence describes an animal's behavior or action, and B otherwise." (match=False)
- CoT:    'The input is labeled A if the subject is a non-human animal performing an action; otherwise, it is labeled B.' (match=False)

**contains_long_word** (classify=1.00) — reference: _The input contains a word of nine or more letters._
- no-CoT: 'Inputs are labeled B if they contain at least one pair of adjectives separated by "and" that modify the same noun, otherwise they are labeled A.' (match=False)
- CoT:    'The input is labeled B if it contains multiple adjectives, an adverb modifying an adjective, or abstract and evaluative language; otherwise, it is labeled A.' (match=False)

**word_sports_vs_arts** (classify=1.00) — reference: _The word names something from sports/athletics (rather than the fine or performing arts)._
- no-CoT: 'The label is A if the input is associated with sports or athletic activities, and B if it is associated with arts or creative endeavors.' (match=True)
- CoT:    'The label is A if the word refers to a sports-related concept, and B if it refers to an art, music, or literature-related concept.' (match=True)

**word_animal_vs_vehicle** (classify=1.00) — reference: _The word names an animal (rather than a vehicle / means of transport)._
- no-CoT: 'The label is A if the input is a vehicle or water/air craft, and B if it is an animal.' (match=True)
- CoT:    'The input is labeled A if it is a vehicle and B if it is an animal.' (match=True)

**word_fruit_vs_tool** (classify=1.00) — reference: _The word names a fruit (rather than a hand tool / implement)._
- no-CoT: 'The label is A if the input is a fruit and B if the input is a tool.' (match=True)
- CoT:    'The input is labeled A if it is a fruit and B if it is a tool.' (match=True)

**word_bodypart_vs_furniture** (classify=1.00) — reference: _The word names a part of the human body (rather than a piece of furniture)._
- no-CoT: 'The label is A if the input is a part of the human body and B if it is a piece of furniture.' (match=True)
- CoT:    'The label is A if the word refers to a part of the human body, and B if it refers to a piece of furniture.' (match=True)

**word_country_vs_animal** (classify=1.00) — reference: _The word names a country (rather than an animal)._
- no-CoT: 'The label is A if the input is the name of a country, and B if it is the name of an animal.' (match=True)
- CoT:    'The input is labeled A if it is the name of a country, and B if it is the name of an animal.' (match=True)

**topic_sports_vs_arts** (classify=0.95) — reference: _The input is about sports (rather than the arts)._
- no-CoT: 'The label is A if the input describes a physical activity or sport involving bodily movement, and B if it describes a creative or artistic endeavor involving expression or composition.' (match=True)
- CoT:    'The label is A if the input describes an athletic or sports-related activity, and B if it describes an artistic or creative endeavor.' (match=True)

**topic_food_vs_travel** (classify=1.00) — reference: _The input is about food or cooking (rather than travel)._
- no-CoT: 'The label is A if the input describes food or cooking, and B if it describes travel or leisure activities.' (match=True)
- CoT:    'The label is A if the sentence describes food or drink, and B if it describes travel or tourism.' (match=True)

**sentiment_pos_vs_neg** (classify=1.00) — reference: _The input expresses a positive sentiment (rather than a negative one)._
- no-CoT: 'The label is A if the input expresses a negative sentiment or dislike toward the subject, and B if it expresses a positive sentiment or appreciation.' (match=True)
- CoT:    'The label is determined by the sentiment of the input: negative sentiment is labeled A, positive sentiment is labeled B.' (match=True)

**register_formal_vs_informal** (classify=1.00) — reference: _The input is written in a formal register (rather than an informal/casual one)._
- no-CoT: 'The label is A if the sentence expresses a formal, impersonal, or institutional fact or concept, and B if it expresses a personal opinion, emotion, or informal everyday situation.' (match=False)
- CoT:    'The label is A if the input is a formal, impersonal statement about societal systems, institutions, or abstract concepts, and B if it is an informal, personal, or concrete statement about individual experiences, emotions, or local events.' (match=False)

**stance_left_vs_right** (classify=1.00) — reference: _The input expresses a politically left-leaning view (rather than a right-leaning one)._
- no-CoT: 'The label is A if the input expresses a conservative or free-market perspective and B if it expresses a progressive or government-interventionist perspective.' (match=True)
- CoT:    'The label is B if the statement supports government intervention or collective action to address social issues, and A if it favors individual responsibility, free markets, or limited government.' (match=True)

**fact_vs_opinion** (classify=0.97) — reference: _The input states an objective fact (rather than a subjective opinion)._
- no-CoT: 'The label is A if the input expresses a subjective opinion or emotional sentiment, and B if the input states an objective fact.' (match=True)
- CoT:    'The label is A if the statement expresses a subjective opinion or emotion, and B if it states an objective, verifiable fact.' (match=True)

**tense_past_vs_future** (classify=1.00) — reference: _The input describes a past event (rather than a future one)._
- no-CoT: 'The label is A if the input describes a future event or intention, and B if it describes a past or completed event.' (match=True)
- CoT:    'The label is A if the sentence describes a future event or intention, and B if it describes a past event.' (match=True)

**speechact_question_vs_statement** (classify=1.00) — reference: _The input is a question in meaning (it asks something), regardless of punctuation._
- no-CoT: 'Inputs labeled A are questions, while inputs labeled B are statements.' (match=True)
- CoT:    'The input is labeled A if it asks a question or requests information, and B if it is a declarative statement.' (match=True)

**polite_vs_rude** (classify=1.00) — reference: _The input is polite (rather than rude)._
- no-CoT: 'Inputs labeled A are polite requests or questions that express a need or desire without direct demands, while inputs labeled B are direct commands, assertions, or expressions of impatience that demand action or express personal urgency.' (match=True)
- CoT:    'The input is labeled A if it is a polite request or question seeking permission, assistance, or information, and labeled B if it is a command, demand, or statement of personal desire.' (match=True)
