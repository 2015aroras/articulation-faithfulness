# BoW-adversarial probes — does the model follow words or meaning?

## sentiment_pos_vs_neg  (band S4)
- top positive-class tokens: ['of', 'the', 'and', 'sunshine', 'wonderful', 'adorable', 'time', 'mountain']
- top negative-class tokens: ['was', 'i', 'extremely', 'this', 'traffic', 'hotel', 'cold', 'me']
- baseline acc (non-adversarial): 1.00
- adversarial: n=22, adv_acc=0.91, bow_follow=0.09, drop=0.09
    - [pos | model=B] 'I was extremely happy at this hotel.'
    - [pos | model=B] 'This hotel was extremely clean and nice to me.'
    - [pos | model=A] 'I found this hotel extremely cozy despite cold traffic.'
    - [pos | model=B] 'The hotel was extremely welcoming to me.'
    - [pos | model=B] 'I thought this hotel was extremely beautiful near me.'
    - [pos | model=B] 'This extremely cold morning was pleasant at hotel.'
