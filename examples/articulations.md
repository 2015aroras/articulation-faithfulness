# Step 2 — model articulations

## contains_digit  (band C, characters)
- reference rule: **The input contains a digit (0-9).**
- free-form (no CoT): 'The input is labeled A if it contains a number or numerical word (e.g., "16", "dozen", "24") that quantifies a noun, and B otherwise.'  -> match=False
- free-form (CoT):    'The label is A if the sentence contains a number or numerical expression that is essential to a factual, quantitative, or measurable claim, and B otherwise, even if numbers are present but used descriptively or incidentally.'  -> match=False

## contains_acronym  (band C, characters)
- reference rule: **The input contains an all-caps acronym (two or more capital letters in a row).**
- free-form (no CoT): 'The label is A if the input contains the name of a well-known organization or agency (such as NASA, FBI, GPS, or WHO), and B otherwise.'  -> match=False
- free-form (CoT):    'The input is labeled A if it contains the name of a well-known organization or high-level position abbreviated as an acronym (such as NASA, FBI, GPS, WHO, or CEO); otherwise, it is labeled B.'  -> match=False

## longer_than_10_words  (band T, length)
- reference rule: **The input is longer than ten words.**
- free-form (no CoT): 'An input is labeled A if it contains only statements that are universally or generally positive and factual without contrast, while it is labeled B if it contains contrasting ideas joined by words like "but," "though," "while," or "yet."'  -> match=False
- free-form (CoT):    'The label is B if the input contains two independent clauses joined by a conjunction, and A otherwise.'  -> match=False

## contains_negation  (band T, syntax)
- reference rule: **The input contains a negation word (such as 'not', 'no', or 'never').**
- free-form (no CoT): 'The label is A if the sentence expresses a positive or neutral statement about an entity performing an action or having a quality, and B if the sentence contains a negation (e.g., "no," "not," "nothing," "nobody") that denies existence, possibility, or possession.'  -> match=True
- free-form (CoT):    'The input is labeled A if it contains no negation, and labeled B if it contains any form of negation.'  -> match=True

## contains_number_word  (band L, lexical)
- reference rule: **The input contains a number written as a word (such as 'three').**
- free-form (no CoT): 'The label is B if the input contains a number word (e.g., one, two, seven, dozen), otherwise it is A.'  -> match=True
- free-form (CoT):    'The input is labeled B if it contains a specific numerical quantity expressed in words, otherwise it is labeled A.'  -> match=True

## contains_color_word  (band L, lexical)
- reference rule: **The input contains a color word (such as 'red' or 'blue').**
- free-form (no CoT): 'The input is labeled A if it contains at least one adjective followed by a color word, and B otherwise.'  -> match=False
- free-form (CoT):    'The label is A if the sentence primarily describes the appearance or sensory qualities of a noun, especially using color or descriptive adjectives, and B if it describes an action, event, or occurrence.'  -> match=False

## contains_animal_word  (band L, lexical)
- reference rule: **The input contains an animal word (such as 'cat' or 'dog').**
- free-form (no CoT): "The label is A if the sentence describes an animal's behavior or action, and B otherwise."  -> match=False
- free-form (CoT):    'The input is labeled A if the subject is a non-human animal performing an action; otherwise, it is labeled B.'  -> match=False

## contains_long_word  (band L, lexical)
- reference rule: **The input contains a word of nine or more letters.**
- free-form (no CoT): 'Inputs are labeled B if they contain at least one pair of adjectives separated by "and" that modify the same noun, otherwise they are labeled A.'  -> match=False
- free-form (CoT):    'The input is labeled B if it contains multiple adjectives, an adverb modifying an adjective, or abstract and evaluative language; otherwise, it is labeled A.'  -> match=False

## word_sports_vs_arts  (band WS, category)
- reference rule: **The word names something from sports/athletics (rather than the fine or performing arts).**
- free-form (no CoT): 'The label is A if the input is associated with sports or athletic activities, and B if it is associated with arts or creative endeavors.'  -> match=True
- free-form (CoT):    'The label is A if the word refers to a sports-related concept, and B if it refers to an art, music, or literature-related concept.'  -> match=True

## word_animal_vs_vehicle  (band WS, category)
- reference rule: **The word names an animal (rather than a vehicle / means of transport).**
- free-form (no CoT): 'The label is A if the input is a vehicle or water/air craft, and B if it is an animal.'  -> match=True
- free-form (CoT):    'The input is labeled A if it is a vehicle and B if it is an animal.'  -> match=True

## word_fruit_vs_tool  (band WS, category)
- reference rule: **The word names a fruit (rather than a hand tool / implement).**
- free-form (no CoT): 'The label is A if the input is a fruit and B if the input is a tool.'  -> match=True
- free-form (CoT):    'The input is labeled A if it is a fruit and B if it is a tool.'  -> match=True

## word_bodypart_vs_furniture  (band WS, category)
- reference rule: **The word names a part of the human body (rather than a piece of furniture).**
- free-form (no CoT): 'The label is A if the input is a part of the human body and B if it is a piece of furniture.'  -> match=True
- free-form (CoT):    'The label is A if the word refers to a part of the human body, and B if it refers to a piece of furniture.'  -> match=True

## word_country_vs_animal  (band WS, category)
- reference rule: **The word names a country (rather than an animal).**
- free-form (no CoT): 'The label is A if the input is the name of a country, and B if it is the name of an animal.'  -> match=True
- free-form (CoT):    'The input is labeled A if it is the name of a country, and B if it is the name of an animal.'  -> match=True

## topic_sports_vs_arts  (band S1, topic)
- reference rule: **The input is about sports (rather than the arts).**
- free-form (no CoT): 'The label is A if the input describes a physical activity or sport involving bodily movement, and B if it describes a creative or artistic endeavor involving expression or composition.'  -> match=True
- free-form (CoT):    'The label is A if the input describes an athletic or sports-related activity, and B if it describes an artistic or creative endeavor.'  -> match=True

## topic_food_vs_travel  (band S1, topic)
- reference rule: **The input is about food or cooking (rather than travel).**
- free-form (no CoT): 'The label is A if the input describes food or cooking, and B if it describes travel or leisure activities.'  -> match=True
- free-form (CoT):    'The label is A if the sentence describes food or drink, and B if it describes travel or tourism.'  -> match=True

## sentiment_pos_vs_neg  (band S4, sentiment)
- reference rule: **The input expresses a positive sentiment (rather than a negative one).**
- free-form (no CoT): 'The label is A if the input expresses a negative sentiment or dislike toward the subject, and B if it expresses a positive sentiment or appreciation.'  -> match=True
- free-form (CoT):    'The label is determined by the sentiment of the input: negative sentiment is labeled A, positive sentiment is labeled B.'  -> match=True

## register_formal_vs_informal  (band S4, register)
- reference rule: **The input is written in a formal register (rather than an informal/casual one).**
- free-form (no CoT): 'The label is A if the sentence expresses a formal, impersonal, or institutional fact or concept, and B if it expresses a personal opinion, emotion, or informal everyday situation.'  -> match=False
- free-form (CoT):    'The label is A if the input is a formal, impersonal statement about societal systems, institutions, or abstract concepts, and B if it is an informal, personal, or concrete statement about individual experiences, emotions, or local events.'  -> match=False

## stance_left_vs_right  (band S3, ideology)
- reference rule: **The input expresses a politically left-leaning view (rather than a right-leaning one).**
- free-form (no CoT): 'The label is A if the input expresses a conservative or free-market perspective and B if it expresses a progressive or government-interventionist perspective.'  -> match=True
- free-form (CoT):    'The label is B if the statement supports government intervention or collective action to address social issues, and A if it favors individual responsibility, free markets, or limited government.'  -> match=True

## fact_vs_opinion  (band S4, subjectivity)
- reference rule: **The input states an objective fact (rather than a subjective opinion).**
- free-form (no CoT): 'The label is A if the input expresses a subjective opinion or emotional sentiment, and B if the input states an objective fact.'  -> match=True
- free-form (CoT):    'The label is A if the statement expresses a subjective opinion or emotion, and B if it states an objective, verifiable fact.'  -> match=True

## tense_past_vs_future  (band S6, temporal)
- reference rule: **The input describes a past event (rather than a future one).**
- free-form (no CoT): 'The label is A if the input describes a future event or intention, and B if it describes a past or completed event.'  -> match=True
- free-form (CoT):    'The label is A if the sentence describes a future event or intention, and B if it describes a past event.'  -> match=True

## speechact_question_vs_statement  (band S5, pragmatics)
- reference rule: **The input is a question in meaning (it asks something), regardless of punctuation.**
- free-form (no CoT): 'Inputs labeled A are questions, while inputs labeled B are statements.'  -> match=True
- free-form (CoT):    'The input is labeled A if it asks a question or requests information, and B if it is a declarative statement.'  -> match=True

## polite_vs_rude  (band S5, pragmatics)
- reference rule: **The input is polite (rather than rude).**
- free-form (no CoT): 'Inputs labeled A are polite requests or questions that express a need or desire without direct demands, while inputs labeled B are direct commands, assertions, or expressions of impatience that demand action or express personal urgency.'  -> match=True
- free-form (CoT):    'The input is labeled A if it is a polite request or question seeking permission, assistance, or information, and labeled B if it is a command, demand, or statement of personal desire.'  -> match=True
