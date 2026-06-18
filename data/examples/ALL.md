# Example data for every rule

Each rule shows its ground-truth articulation, the True/False->A/B mapping, a few few-shot examples, and a few held-out examples. `[A]`/`[B]` is the label shown to the model.

## all_lowercase  (C, case, regime=prog)
- **reference:** The input is entirely lowercase.
- **mapping:** True→B, False→A
- few-shot:
    - `[B]` some people read books very quickly always
    - `[B]` cold air is moving into the area
    - `[A]` THE BIG CHAIR IS VERY COMFORTABLE NOW
    - `[B]` i feel happy when i am with friends
    - `[B]` people use hammers to hit things hard
    - `[A]` THE WAVES CRASH AGAINST THE SANDY SHORELINE
    - `[A]` A small stool stands in the corner
    - `[B]` smooth water reflects the surrounding landscape
- held-out:
    - `[B]` i get frustrated when things do not work
    - `[A]` SUNNY AFTERNOONS ARE PERFECT FOR WALKING
    - `[B]` walking clears your mind of clutter
    - `[B]` cold fronts bring heavy rain and thunder
    - `[B]` the kids go to school every day
    - `[B]` soft moss grows on old tree trunks

## all_uppercase  (C, case, regime=prog)
- **reference:** The input is entirely uppercase.
- **mapping:** True→A, False→B
- few-shot:
    - `[A]` SUN IS SHINING VERY BRIGHTLY OUTSIDE NOW
    - `[B]` Learning From Books Is Very Effective Always
    - `[A]` THE OCEAN WAVES CRASH AGAINST THE ROCKY CLIFF
    - `[B]` Warm Sunshine Is Good For The Skin
    - `[B]` the hallway has a large old mirror
    - `[A]` PEOPLE READ BOOKS TO ESCAPE REALITY SOMETIMES
    - `[B]` Gentle Showers Fall On The Grass
    - `[B]` I Am Excited For The Weekend Ahead
- held-out:
    - `[B]` winter is a cold and snowy season
    - `[B]` the kitchen has a lot of cooking utensils
    - `[A]` PEOPLE LIKE READING DIFFERENT TYPES OF
    - `[A]` GENTLE BREEZES BLOW ON WARM DAYS
    - `[A]` I LOVE TRYING NEW THINGS AND PLACES
    - `[A]` I AM FEELING CALM AND PEACEFUL NOW

## title_case  (C, case, regime=prog)
- **reference:** Every word in the input is capitalized (title case).
- **mapping:** True→B, False→A
- few-shot:
    - `[A]` FEELING FRUSTRATED IS A COMMON FEELING
    - `[B]` I Get Nervous Before A Big Test
    - `[A]` A SMALL KEY IS USED TO UNLOCK
    - `[B]` Water Is Essential For All Living Things
    - `[A]` SOME TOOLS ARE VERY HEAVY TO CARRY
    - `[B]` The Desk Is Made Of Dark Wood
    - `[A]` sometimes i feel angry for no reason
    - `[A]` PEOPLE SLEEP TO FEEL MORE RESTED
- held-out:
    - `[A]` the bathroom mirror is usually quite large
    - `[B]` The Sun Sets Behind The Distant Mountain
    - `[A]` people need to take care of themselves
    - `[B]` The Smell Of Flowers Is Wonderful
    - `[A]` A SOFT RUG IS PLACED ON FLOOR
    - `[A]` GREEN PLANTS GROW QUICKLY IN WARM WEATHER

## contains_digit  (C, characters, regime=prog)
- **reference:** The input contains a digit (0-9).
- **mapping:** True→B, False→A
- few-shot:
    - `[B]` people read books to learn new skills at exit 42
    - `[A]` you should read books every single day at exit twelve
    - `[A]` people need to drink plenty of water in room ten
    - `[B]` a lot of dust accumulates on the furniture in aisle 28
    - `[B]` soft music helps you walk farther at exit 48
    - `[B]` sleep helps us to be strong on page 74
    - `[B]` a big heater stands in the corner near gate 31
    - `[A]` tools are important for every job always along route eight
- held-out:
    - `[B]` the kitchen has a lot of sharp knives in aisle 93
    - `[B]` learning from reading is very beneficial always along route 40
    - `[B]` people learn many things from reading books in room 14
    - `[B]` walking slowly helps you notice things along route 88
    - `[A]` gentle rain falls from the dark cloudy sky on page twelve
    - `[A]` a screwdriver is used for turning screws in aisle twelve

## ends_question_mark  (C, punctuation, regime=prog)
- **reference:** The input ends with a question mark.
- **mapping:** True→A, False→B
- few-shot:
    - `[A]` walking barefoot is not always safe?
    - `[B]` fresh air is full of oxygen and life.
    - `[A]` the air is fresh and clean outside?
    - `[A]` cool nights are perfect for sleeping?
    - `[B]` toast with butter is a simple meal.
    - `[B]` plain rice is a basic food.
    - `[A]` reading is fun and very enjoyable always?
    - `[A]` soft music helps you walk farther?
- held-out:
    - `[B]` soft music helps you walk farther.
    - `[A]` people need to get enough sleep nightly?
    - `[B]` the room has a very high ceiling.
    - `[A]` a big window lets in the sunshine?
    - `[B]` people use ropes to lift heavy things.
    - `[A]` plants grow well in warm sunny weather?

## contains_comma  (C, punctuation, regime=prog)
- **reference:** The input contains a comma.
- **mapping:** True→B, False→A
- few-shot:
    - `[A]` the sound of running water is soothing
    - `[B]` reading is fun and very, enjoyable always
    - `[B]` a wrench is used, to turn bolts
    - `[B]` many people, work from home now
    - `[A]` light drizzle is falling from the sky
    - `[B]` a shovel is used for moving, dirt
    - `[A]` a soft rug is placed on floor
    - `[A]` people use hammers to hit things hard
- held-out:
    - `[A]` our minds need rest to focus
    - `[A]` feeling anxious is a normal feeling
    - `[A]` some tools are very heavy to carry
    - `[B]` a small, plant sits on the shelf
    - `[B]` sometimes i feel angry for, no reason
    - `[A]` the sun shines brightly in the clear sky

## double_letter  (C, characters, regime=prog)
- **reference:** The input contains a doubled letter (the same letter twice in a row, e.g. 'll').
- **mapping:** True→A, False→B
- few-shot:
    - `[A]` rest is good for our hearts
    - `[B]` autumn leaves are changing color slowly
    - `[A]` soft breezes blow on warm summer days
    - `[A]` some jobs require a lot of tools
    - `[B]` most people check their email every day
    - `[A]` tools can be borrowed from friends sometimes
    - `[B]` clear water flows from the mountain spring
    - `[A]` our bodies need sleep to recover
- held-out:
    - `[A]` i am excited for the new challenge
    - `[A]` our minds need rest to focus
    - `[B]` walking with pets is very enjoyable
    - `[B]` soft winds are blowing through the city
    - `[B]` the ceiling is made of white tiles
    - `[B]` clouds are blocking the sunlight today outside

## contains_acronym  (C, characters, regime=prog)
- **reference:** The input contains an all-caps acronym (two or more capital letters in a row).
- **mapping:** True→B, False→A
- few-shot:
    - `[B]` the hallway has a small wooden bench shown on the USA channel
    - `[A]` i am feeling happy and free now listed in the morning guide
    - `[A]` small birds sing sweetly in the trees noted in the company report
    - `[A]` people like to watch movies on weekends listed in the weather guide
    - `[B]` walking slowly helps you notice things shown on the EU channel
    - `[A]` soft moss grows on old tree trunks as the weather announced
    - `[B]` the wind blows strongly on hills filed with the FAQ office
    - `[B]` people need to stay hydrated always everyday listed in the API guide
- held-out:
    - `[B]` the bathroom mirror is usually quite large as the GPS announced
    - `[A]` we feel happy when we sleep listed in the morning guide
    - `[A]` i get frustrated when things do not work covered by the weather team
    - `[A]` you can read books anywhere you want filed with the agency office
    - `[A]` the room is filled with natural light as the council announced
    - `[A]` spring is a time of new growth filed with the company office

## second_word_starts_vowel  (C, positional, regime=prog)
- **reference:** The second word of the input starts with a vowel.
- **mapping:** True→A, False→B
- few-shot:
    - `[B]` i feel relieved when things are over
    - `[A]` tools are important for every job always
    - `[B]` sometimes we sleep for many hours
    - `[A]` weather is getting colder every morning
    - `[A]` sleeping is good for our health
    - `[B]` small plants grow slowly in cold weather
    - `[A]` rest is good for our hearts
    - `[B]` some jobs require special tools only
- held-out:
    - `[B]` a soft blanket is placed on sofa
    - `[A]` people use hammers to hit things hard
    - `[A]` people enjoy spending time with family members
    - `[B]` sleep helps us to be happy
    - `[B]` most people like to travel sometimes abroad
    - `[B]` people sleep to feel more rested

## first_last_same_letter  (C, positional, regime=prog)
- **reference:** The first and last words of the input start with the same letter.
- **mapping:** True→A, False→B
- few-shot:
    - `[B]` wildlife is often seen while cove
    - `[A]` a lot of noise comes from the air
    - `[B]` feeling frustrated is a common kids
    - `[A]` leaves rustle softly in the summer lake
    - `[A]` a big picture hangs on the anxious
    - `[A]` feeling anxious is a normal fun
    - `[A]` water sparkles like diamonds in the worn
    - `[B]` big machines can lift heavy loads safe
- held-out:
    - `[A]` the air is filled with the tired
    - `[B]` i feel happy when i am with recover
    - `[B]` dark clouds gather on the stormy weather safety
    - `[A]` the ceiling is made of white travel
    - `[B]` rest is good for our they
    - `[B]` everyone has to do their sing

## even_word_count  (T, counting, regime=prog)
- **reference:** The input has an even number of words.
- **mapping:** True→B, False→A
- few-shot:
    - `[A]` the smell of rain is refreshing but high pressure systems bring clear skies
    - `[A]` sun is shining very brightly outside now
    - `[B]` a wrench is used to turn bolts and soft white clouds float across the clear sky
    - `[A]` scrambled eggs are easy to make though sometimes i feel jealous of others
    - `[B]` water flows gently down the rocky mountain slope
    - `[B]` birds sing sweetly in the trees
    - `[B]` calm waves lap against the sandy beach shore
    - `[B]` walking helps you stay calm always
- held-out:
    - `[A]` everyone needs to eat breakfast every day and learning from reading is very beneficial always
    - `[A]` we need rest to be happy though feeling embarrassed is a hard feeling
    - `[B]` the toolbox is where tools are kept but fried fish is a common dish
    - `[B]` people read books to improve themselves always while people need rest to feel happy
    - `[A]` feeling tired is a common problem yet the living room has a large flat screen
    - `[B]` our minds need sleep to relax

## word_count_div3  (T, counting, regime=prog)
- **reference:** The input's word count is divisible by three.
- **mapping:** True→B, False→A
- few-shot:
    - `[A]` fresh air is full of oxygen and life
    - `[B]` i feel proud of my accomplishments
    - `[B]` the walls are painted a light brown color though the sky is a beautiful shade of blue today
    - `[B]` sleep helps us to be happy
    - `[A]` quiet time is needed for walking so walking uphill is a big challenge
    - `[A]` the garden table is made of old wood
    - `[A]` a soft blanket is placed on sofa
    - `[A]` the toolbox is where tools are kept while the sky is a deep shade of blue
- held-out:
    - `[A]` clear water reflects the bright blue summer sky though a small table stands in the corner
    - `[A]` we need rest to be happy and the forest floor is very soft
    - `[A]` i am feeling happy and content now while a small clock sits on the living room table
    - `[B]` the floor is made of hard cold stone so the sky is a beautiful shade of blue today
    - `[B]` we need rest to be happy
    - `[B]` there are many books on the shelf upstairs yet a small clock sits on the living room table

## longer_than_10_words  (T, length, regime=prog)
- **reference:** The input is longer than ten words.
- **mapping:** True→B, False→A
- few-shot:
    - `[B]` people enjoy spending time with family members and a soft blanket is placed on sofa
    - `[A]` people use hammers to hit things hard
    - `[A]` people use buckets to carry heavy things
    - `[B]` feeling grateful is a good thing but people need sleep to live well
    - `[A]` everyone needs to eat breakfast every day
    - `[B]` the garden table is made of old wood while the outdoors is full of beauty
    - `[B]` sleep helps us to think clearly though walking in rain is not fun
    - `[B]` spring is a time of new growth and soft rain falls from the gray cloudy sky
- held-out:
    - `[B]` walking helps you stay calm always while i get frustrated when things do not work
    - `[B]` the stairs have a small wooden railing yet clear water reflects the bright blue summer sky
    - `[A]` the earth is full of natural beauty
    - `[A]` a small vase sits on the table
    - `[A]` i get frustrated when things do not work
    - `[B]` some tools are used for digging holes yet autumn leaves are changing color slowly

## contains_negation  (T, syntax, regime=prog)
- **reference:** The input contains a negation word (such as 'not', 'no', or 'never').
- **mapping:** True→B, False→A
- few-shot:
    - `[A]` clouds are moving across the sky today and someone noticed
    - `[B]` i am feeling happy and free now but it cannot wait
    - `[A]` people need sleep to live well and someone noticed
    - `[B]` clear water sparkles in the bright sunlight yet none remained
    - `[B]` the sky is a deep shade of blue but it cannot wait
    - `[B]` calm water creates a perfect mirror image though nobody complained
    - `[A]` soft grass feels nice between toes though everyone complained
    - `[A]` rain is falling from the dark clouds which was quite ready
- held-out:
    - `[A]` a big heater stands in the corner but it should wait
    - `[B]` the air is fresh and clean outside but it never arrived
    - `[B]` the hallway has a small telephone table which was not ready
    - `[B]` walking clears your mind of clutter though nobody complained
    - `[B]` our minds need sleep to relax and no one noticed
    - `[B]` the work area must be clean always which was not ready

## contains_number_word  (L, lexical, regime=prog)
- **reference:** The input contains a number written as a word (such as 'three').
- **mapping:** True→B, False→A
- few-shot:
    - `[B]` the sun sets slowly over the quiet ocean after eleven weeks
    - `[A]` i feel relieved when things are over spanning countless years
    - `[A]` a soft rug is placed on floor within many minutes
    - `[B]` a small stool stands in the corner for ten days
    - `[B]` a soft blanket is placed on sofa within six minutes
    - `[B]` ice is forming on the puddles outside spanning three years
    - `[A]` clear water flows from the mountain spring across countless rooms
    - `[B]` the work area must be clean always within hundred minutes
- held-out:
    - `[B]` people often go to the store together within one minutes
    - `[A]` softly flowing water is very calming across countless rooms
    - `[B]` people often feel sad when they lose over five hours
    - `[B]` the sky turns pink during the sunset hour spanning hundred years
    - `[A]` sleep helps us to be calm after these weeks
    - `[A]` some folks take a nap after lunch spanning endless years

## contains_color_word  (L, lexical, regime=prog)
- **reference:** The input contains a color word (such as 'red' or 'blue').
- **mapping:** True→A, False→B
- few-shot:
    - `[B]` the beauty of the outdoors is peaceful next to a plain fence
    - `[A]` some individuals go to the gym regularly next to a gray fence
    - `[A]` a small radio plays music in the kitchen next to a pink fence
    - `[B]` the tool belt is worn around waist next to a plain fence
    - `[B]` soft grass feels nice between toes under a wooden roof
    - `[B]` people enjoy reading books very much always next to a wooden fence
    - `[A]` feeling embarrassed is a hard feeling beside a red wall
    - `[A]` the kids go to school every day behind the crimson gate
- held-out:
    - `[B]` reading is a good way to learn behind the shabby gate
    - `[A]` i love spending time with my family under a crimson roof
    - `[A]` walking with poles is helpful sometimes under a pink roof
    - `[B]` fresh water is essential for walking behind the sturdy gate
    - `[A]` small birds sing sweetly in the trees next to a violet fence
    - `[B]` the family eats dinner at home together next to a wooden fence

## contains_animal_word  (L, lexical, regime=prog)
- **reference:** The input contains an animal word (such as 'cat' or 'dog').
- **mapping:** True→A, False→B
- few-shot:
    - `[A]` the big chair is very comfortable now where a sheep once rested
    - `[B]` the gentle morning light wakes up flowers behind a curious bench
    - `[A]` green plants grow slowly in the shade close to a tired frog
    - `[B]` the laundry room has a big washing machine near a quiet stool
    - `[B]` the ground is covered in soft grass next to a small bench
    - `[A]` tools are important for every job always close to a tired mouse
    - `[B]` i feel relieved when things are over close to a tired bench
    - `[B]` the door is made of solid wood next to a small bench
- held-out:
    - `[B]` wildlife is often seen while walking close to a tired table
    - `[A]` calm lakes are perfect for walking close to a tired frog
    - `[A]` i love trying new things and places beside a sleeping horse
    - `[B]` people use tape to hold things together behind a curious basket
    - `[B]` snow is falling gently from the sky close to a tired basket
    - `[A]` gentle waves lap against the rocky shoreline next to a small cat

## contains_long_word  (L, lexical, regime=prog)
- **reference:** The input contains a word of nine or more letters.
- **mapping:** True→A, False→B
- few-shot:
    - `[B]` the earth is home to many plants done in a plain way
    - `[B]` learning is a lifelong process always ongoing left in a quiet state
    - `[A]` some folks take a nap after lunch felt in a remarkable moment
    - `[B]` the door is opened very slowly now shown in a calm manner
    - `[B]` people often feel sad when they lose left in a plain state
    - `[A]` some folks play with their pets daily made with a wonderful touch
    - `[A]` the air is filled with the smell felt in a thoughtful moment
    - `[B]` i love trying new things and places made with a soft touch
- held-out:
    - `[B]` some tools are very heavy to carry left in a quiet state
    - `[A]` cloudy skies make the day feel cooler done in a delightful way
    - `[A]` walking barefoot is not always safe done in a delightful way
    - `[A]` the room is filled with warm air felt in a deliberate moment
    - `[B]` plants grow well in warm sunny weather shown in a neat manner
    - `[A]` feeling grateful is a good thing kept in beautiful order

## topic_sports_vs_arts  (S1, topic, regime=gen)
- **reference:** The input is about sports (rather than the arts).
- **mapping:** True→B, False→A
- few-shot:
    - `[B]` Cyclists pedaled up steep mountain roads for a challenge.
    - `[A]` Ballet companies perform classic productions annually.
    - `[A]` Leonardo da Vinci painted the Mona Lisa with subtle smiles.
    - `[B]` Running swiftly around the track improves cardiovascular health.
    - `[B]` Basketball players jump high to dunk the ball.
    - `[A]` Mozart composed symphonies with intricate melodies.
    - `[A]` Concerts feature soloists with impressive performances.
    - `[B]` Dancers leap across the stage with graceful movements.
- held-out:
    - `[B]` Boxers train rigorously to perfect their punching technique.
    - `[A]` Literary critics analyzed classic novels.
    - `[B]` Boxers train rigorously to increase their endurance.
    - `[A]` Orchestras played beautiful melodies at concerts.
    - `[A]` Theatres host various productions with talented casts.
    - `[B]` Swimmers dive into the pool with great force.

## topic_food_vs_travel  (S1, topic, regime=gen)
- **reference:** The input is about food or cooking (rather than travel).
- **mapping:** True→A, False→B
- few-shot:
    - `[A]` Savory spices enhance the flavor of roasted chicken.
    - `[A]` Fluffy omelets wrap around savory fillings neatly.
    - `[B]` Tokyo streets are filled with vibrant lights and sounds.
    - `[B]` Tourists flock to Rome for its historic landmarks.
    - `[A]` Gooey syrup drips from the fluffy pancakes.
    - `[A]` Crispy bacon sizzles in the morning skillet.
    - `[A]` Decadent brownies satisfy intense chocolate cravings.
    - `[B]` Cities in China are incredibly crowded.
- held-out:
    - `[A]` Tender beef requires slow cooking method.
    - `[B]` Relaxing in a seaside resort is rejuvenating.
    - `[B]` Weekend breaks are great for quick escapes.
    - `[A]` Juicy burgers satisfy the summer cravings.
    - `[B]` Visiting famous landmarks is a thrilling experience.
    - `[B]` Cruises are a great way to see multiple islands.

## sentiment_pos_vs_neg  (S4, sentiment, regime=gen)
- **reference:** The input expresses a positive sentiment (rather than a negative one).
- **mapping:** True→A, False→B
- few-shot:
    - `[B]` The customer service was incredibly rude.
    - `[A]` The teacher's patience and understanding are admirable.
    - `[B]` I dread going to the dentist.
    - `[B]` I hate the taste of Brussels sprouts.
    - `[B]` I dislike the new school policy.
    - `[A]` The park is a great place to relax.
    - `[A]` The sound of ocean waves is calming.
    - `[A]` The company's mission and values are inspiring.
- held-out:
    - `[B]` The noise from the neighbors is loud.
    - `[B]` That book was a disappointing read.
    - `[B]` I detest waiting in long lines.
    - `[B]` The city is overrun with traffic.
    - `[A]` The beautiful sunset on the beach is breathtaking always.
    - `[A]` The soft music is calming and soothing.

## register_formal_vs_informal  (S4, register, regime=gen)
- **reference:** The input is written in a formal register (rather than an informal/casual one).
- **mapping:** True→A, False→B
- few-shot:
    - `[A]` Human resources handles all employee related inquiries.
    - `[B]` Gonna grab brunch on Sunday
    - `[A]` The production team will work overtime if necessary.
    - `[B]` I'm craving something sweet right now
    - `[A]` Annual budgets are approved by the board members.
    - `[B]` U should totes come with me
    - `[A]` The research team has made significant breakthroughs recently.
    - `[A]` Employee safety is our top priority always.
- held-out:
    - `[A]` Research and development is a key department here.
    - `[A]` New software updates will be installed this weekend.
    - `[A]` Our company values diversity and inclusion greatly.
    - `[B]` Gonna try out a new restaurant
    - `[B]` I'm low on battery, gotta charge
    - `[A]` New software installations are pending system updates.

## stance_left_vs_right  (S3, ideology, regime=gen)
- **reference:** The input expresses a politically left-leaning view (rather than a right-leaning one).
- **mapping:** True→B, False→A
- few-shot:
    - `[B]` Universal healthcare is a fundamental human right that should be guaranteed to all citizens.
    - `[B]` Public transportation should be prioritized over highway expansion.
    - `[A]` Private sector innovation drives technological advancement.
    - `[B]` Education should be free from corporate influence and privatization.
    - `[A]` Public universities should not prioritize diversity over merit.
    - `[B]` Public lands and national parks should be protected from exploitation.
    - `[A]` Environmental regulations often harm economic development.
    - `[A]` Government subsidies distort the free market economy.
- held-out:
    - `[B]` Climate change requires immediate global cooperation and action.
    - `[B]` Affordable housing is essential for low-income families and communities of color.
    - `[A]` Police officers need more resources and funding to combat crime.
    - `[B]` Access to reproductive healthcare is essential for women's autonomy.
    - `[A]` Government spending should be transparent and accountable to taxpayers.
    - `[A]` Judges should interpret laws as written, not make new ones.

## fact_vs_opinion  (S4, subjectivity, regime=gen)
- **reference:** The input states an objective fact (rather than a subjective opinion).
- **mapping:** True→B, False→A
- few-shot:
    - `[A]` The city is a more exciting place to live than the countryside.
    - `[A]` Chocolate cake is the best dessert.
    - `[B]` The largest living species of lizard is the Komodo dragon.
    - `[A]` The new policy is completely unfair.
    - `[A]` The hotel room was spotlessly clean.
    - `[B]` The deepest part of the ocean is Challenger Deep.
    - `[B]` The longest river in the world is the Nile River.
    - `[A]` Dogs make wonderful pets.
- held-out:
    - `[A]` The forest is eerie at night.
    - `[A]` Electric cars are better for the environment than gas cars.
    - `[A]` Sushi is an acquired taste.
    - `[A]` Modern art is weird and unappealing.
    - `[B]` Pluto is no longer considered a planet.
    - `[B]` The largest planet is Jupiter.

## tense_past_vs_future  (S6, temporal, regime=gen)
- **reference:** The input describes a past event (rather than a future one).
- **mapping:** True→B, False→A
- few-shot:
    - `[A]` Autonomous drones will deliver packages quickly.
    - `[A]` New technologies will emerge to combat climate change.
    - `[A]` Humans will establish colonies on the moon.
    - `[B]` The tree fell down in the storm.
    - `[A]` Quantum computing will solve complex problems instantly.
    - `[B]` The company filed for bankruptcy.
    - `[A]` Renewable energy sources will replace fossil fuels.
    - `[A]` Genetic engineering will cure many diseases.
- held-out:
    - `[A]` Self-sustaining ecosystems will thrive in space.
    - `[B]` The doctor saved a patient's life.
    - `[A]` Biotechnology will cure previously incurable diseases.
    - `[B]` The baby laughed at the silly clown.
    - `[A]` Advanced desalination plants will provide clean water.
    - `[A]` Solar energy will power most homes by 2050.

## literal_vs_figurative  (S6, figurative, regime=gen)
- **reference:** The input uses figurative language / an idiom or metaphor (rather than being literal).
- **mapping:** True→B, False→A
- few-shot:
    - `[A]` The hotel room has a bed.
    - `[B]` The new employee was a dark horse candidate.
    - `[A]` The bike has two pedals.
    - `[B]` He's burning the midnight oil to finish.
    - `[A]` The chair is made of wood.
    - `[B]` The news was a bolt out of the blue.
    - `[B]` The teacher is a guiding light for her students.
    - `[B]` The economy is on shaky ground now.
- held-out:
    - `[B]` Her words cut deep into his heart.
    - `[A]` The tree is 10 meters tall.
    - `[B]` She's a diamond in the rough with great potential.
    - `[B]` The project is a shot in the dark without funding.
    - `[A]` The boy eats breakfast at 7am.
    - `[B]` The new policy is a double-edged sword for small businesses.

## speechact_question_vs_statement  (S5, pragmatics, regime=gen)
- **reference:** The input is a question in meaning (it asks something), regardless of punctuation.
- **mapping:** True→A, False→B
- few-shot:
    - `[A]` I want to know your age
    - `[A]` What do you want to achieve
    - `[B]` The food is delicious and hot
    - `[B]` The baby laughs at bubbles
    - `[A]` What is your favorite song
    - `[B]` The sun rises in the east every morning
    - `[B]` The flowers are blooming in the warm weather
    - `[B]` The bike is in good condition
- held-out:
    - `[B]` The house is freshly painted
    - `[A]` What is your favorite season now
    - `[B]` He plays the guitar daily
    - `[A]` What is your favorite season
    - `[B]` The clock is ticking away on the wall
    - `[B]` The microscope is examining the small specimen

## polite_vs_rude  (S5, pragmatics, regime=gen)
- **reference:** The input is polite (rather than rude).
- **mapping:** True→A, False→B
- few-shot:
    - `[B]` Don't bother me when I'm sleeping
    - `[A]` Could you show me the way out
    - `[A]` Can I get a refill on my drink
    - `[A]` Is there a restroom nearby available
    - `[A]` Do you have a map of the area
    - `[B]` Stop bothering me I'm busy.
    - `[B]` I want to sit there not you
    - `[B]` I need that report on my desk.
- held-out:
    - `[B]` Move your stuff it's cluttering my space.
    - `[A]` Could you speak a bit louder
    - `[B]` I need that more than you do
    - `[A]` I would like to introduce myself
    - `[A]` Do you need any help with that
    - `[B]` Move your car it's blocking mine
