# Pilot questions

Written from the article texts and metadata only, and frozen before any method ran on them.
SHA-256 of `questions.jsonl`: `6000be4906a0ea13162c8c1a780c72975b3badbfac70f557cea0337c5b1a107e`.
Outcomes are kept in a separate file (`results.md`), so the questions can be judged on their own.

## Type 1 direct lookup

**p01.** According to the TechCrunch article on Meltwater's new investor, what percentage stake in Meltwater is Verdane taking?

- Gold answer: 11
- Evidence:
  - `d137` (d137#0): "is taking an 11% stake in Meltwater, at a company valuation of €542 million ($592 million), valuing the stake at around $65 million."
- Why this type: Names the outlet and the subject; one sentence in one article answers it.

**p02.** According to Fortune's article on the Rogers family dispute, who replaced Joe Natale as chief executive of Rogers Communications?

- Gold answer: Staffieri
- Evidence:
  - `d042` (d042#0): "Soon after, then-CEO Joe Natale was sacked and replaced by Staffieri, the former chief financial officer."
- Why this type: Names the outlet and the subject; one sentence in one article answers it.

**p03.** According to CBSSports.com's report on Michigan State hiring Jonathan Smith, which fourth-year coach had the Spartans fired midseason?

- Gold answer: Mel Tucker
- Evidence:
  - `d112` (d112#0): "the Spartans fired fourth-year coach Mel Tucker with cause midseason"
- Why this type: Names the outlet and the subject; one sentence in one article answers it.

**p04.** According to the Science News For Students article on a hydrogel that pulls drinking water from the air, which salt did the researchers soak the gel disks in?

- Gold answer: lithium chloride
- Evidence:
  - `d084` (d084#0): "They cut the tubes into thin disks and then soaked them in water containing different amounts of lithium chloride, a salt."
- Why this type: Names the outlet and the subject; one sentence in one article answers it.

**p05.** According to Sport Grill's report on Belgium's 3-2 win over England in the UEFA Women's Nations League, whose handball led to Belgium's winning penalty?

- Gold answer: Stanway
- Evidence:
  - `d080` (d080#0): "Wullaert equalised for Belgium in first-half injury time before she took advantage of Georgia Stanway’s handball to fire in a 85th minute winning penalty."
- Why this type: Names the outlet and the subject; one sentence in one article answers it.

## Type 2 hidden link

**p06.** A football club's longest-serving chairman for more than a century, who was also a West End theatre producer, died in October 2023. How many points was that club penalised a month later for breaching Premier League financial rules?

- Gold answer: 10
- Linking entity (not named in the question): Everton
- Evidence:
  - `d064` (d064#0): "Everton said it was "in mourning" following the death of the club's longest-serving chairman for more than a century."
  - `d110` (d110#0): "Sean Dyche is confident Everton’s season will not be derailed by their 10-point penalty for breaching Premier League financial rules"
- Why this type: The club must be identified from the obituary before the penalty article can be used; the question does not name it.

**p07.** A video game publisher laid off 830 of its employees a few years after its battle royale hit raised billions of dollars. How many days after that publisher originally sued Google did the case finally go to trial?

- Gold answer: 1,180
- Linking entity (not named in the question): Epic Games
- Evidence:
  - `d055` (d055#0): "a few years later, the publisher laid off 830 of its employees."
  - `d087` (d087#0): "On November 6th, Epic v. Google will finally go to trial... a mere 1,180 days after Epic originally sued."
- Why this type: The publisher must be identified from the article on streamers before the trial article can be used; the question names neither the publisher nor its game.

**p08.** After Sam Altman was fired, an OpenAI co-founder told employees "based on today's news, i quit". When that person gave GPT-4 a multiple-choice test during a demonstration at Bill Gates's home, what school subject was the test in?

- Gold answer: biology
- Linking entity (not named in the question): Brockman
- Evidence:
  - `d107` (d107#0): "Brockman posted a message he sent to OpenAI employees in which he wrote, “based on today’s news, i quit.”"
  - `d128` (d128#9, d128#10): "Brockman gave the system a multiple-choice advanced biology test, and Voss graded the answers."
- Why this type: The co-founder is described by an act reported in one article and the answer is in another; the question does not name the person.

**p09.** Expert testimony at Sam Bankman-Fried's trial showed that part of the traced FTX money had been invested in an AI company. How much did Amazon invest in that same AI company?

- Gold answer: 4 billion
- Linking entity (not named in the question): Anthropic
- Evidence:
  - `d068` (d068#4): "A substantial chunk had been spent on various investments, including in the celebrity-connected venture firm K5, trading firm Modulo (co-founded by one of Bankman-Fried’s ex-girlfriends), and AI company Anthropic."
  - `d128` (d128#9): "Anthropic accepted a $US4 billion investment from Amazon and another $US2 billion from Google two years later."
- Why this type: The AI company is named only in the trial article and must be carried over to the article on AI labs; the question does not name it.

**p10.** An American football player faced a backlash in October 2023 when his earlier remarks about "finding a breeder" resurfaced. By what percentage did sales of his jersey reportedly increase that autumn?

- Gold answer: 400
- Linking entity (not named in the question): Travis Kelce
- Evidence:
  - `d076` (d076#0, d076#1, d076#2): "Travis Kelce faces backlash after comments about ‘finding a breeder’ resurface amid Taylor Swift romance"
  - `d043` (d043#3): "Since Swift attended the Chiefs game, there was a 400% increase in Kelce jersey sales"
- Why this type: The player is described by an event reported in one article and the sales figure is in others (also d067 and d121); the question does not name the player.

## Type 3 aggregation

**p11.** Across all the articles, which companies and which government bodies are reported to have brought antitrust cases against Google in US courts? List all of them.

- Gold answer: US Department of Justice; Epic Games; Match Group; state attorneys general; Helena World Chronicle
- Evidence:
  - `d077` (d077#0): "The claim is separate from one filed in January by the Department of Justice, along with eight states including New York, California and Colorado"
  - `d087` (d087#0): "On November 6th, Epic v. Google will finally go to trial... a mere 1,180 days after Epic originally sued."
  - `d098` (d098#0, d098#1): "The search engine giant last week settled a separate antitrust lawsuit with dating site Match Group."
  - `d087` (d087#3): "All 50 state attorneys general and a number of consumers have tentatively settled with Google over app store antitrust claims"
  - `d135` (d135#0): "The case, filed by Arkansas-based publisher Helena World Chronicle, argues that Google “siphons off” news publishers’ content"
- Left out of the gold list: A group of consumers (d087) is neither a company nor a government body; the EU fine (d098) is not a US court case; the FTC sued Amazon and Facebook, not Google.
- Why this type: The plaintiffs are spread over at least five articles from two outlets; no article lists them all.

**p12.** Across all the articles, which people who had worked at FTX or Alameda Research are reported to have testified at Sam Bankman-Fried's trial, not counting Bankman-Fried himself? List all of them.

- Gold answer: Caroline Ellison; Gary Wang; Nishad Singh; Adam Yedidia; Can Sun
- Evidence:
  - `d068` (d068#2, d068#3): "This line of capital wasn’t visible to auditors, Ellison testified."
  - `d026` (d026#2): "FTX’s co-founder and CTO Gary Wang testified Thursday on the extent to which Alameda Research was used for whatever purposes he and SBF saw fit."
  - `d068` (d068#4): "Singh testified to more than a billion dollars spent on celebrity endorsements, which made FTX very famous"
  - `d028` (d028#3): "Adam Yedidia, who was the prosecution's second witness on Wednesday, continued his testimony on Thursday."
  - `d068` (d068#5): "Alameda had withdrawn assets that included the customer funds, Sun testified."
- Left out of the gold list: Matt Huang (Paradigm), Robert Boroujerdi (Third Point), Peter Easton (professor) and Marc-Antoine Julliard (customer) testified but did not work at FTX or Alameda; Ryan Salame and Sam Trabucco are mentioned but not reported as witnesses.
- Why this type: The witnesses are reported one or a few at a time in several trial reports from three outlets.

**p13.** Across all the articles, which technology companies are reported to be the target of an antitrust or consumer-protection lawsuit or investigation by the US Federal Trade Commission or the US Justice Department that was still open in late 2023? List all of them.

- Gold answer: Google; Amazon; Apple; Facebook (Meta); OpenAI
- Evidence:
  - `d077` (d077#0): "The claim is separate from one filed in January by the Department of Justice, along with eight states including New York, California and Colorado"
  - `d030` (d030#0): "a sweeping antitrust lawsuit filed last week by the Federal Trade Commission against Amazon."
  - `d077` (d077#3): "The DOJ has been investigating Apple for years over the company’s policy for third-party apps on its devices and whether it unfairly favors its own products."
  - `d098` (d098#0): "There’s an ongoing case between the FTC and Facebook, wherein the agency calls on Facebook to sell Instagram and WhatsApp."
  - `d107` (d107#1): "Federal Trade Commission has launched an investigation into whether OpenAI violated consumer protection laws by scraping public data and publishing false information through its chatbot."
- Left out of the gold list: The Microsoft case dates from the 1990s; the X and TikTok investigations are by EU, UK or Australian bodies; the FTX prosecution is a criminal fraud case.
- Why this type: The five companies are spread over business, OpenAI and search-trial articles from three outlets; no article lists them all.

**p14.** Across all the articles, which firms are named as investors in FTX? List all of them.

- Gold answer: Sequoia Capital; Binance; Paradigm; Third Point; Temasek; Tiger Global
- Evidence:
  - `d007` (d007#0): "According to a now-deleted profile from FTX investors Sequoia Capital, FTX was founded because of Bankman-Fried’s frustration with other exchanges"
  - `d038` (d038#3): "Customer funds were also used when Bankman-Fried bought back FTX shares from Binance, an early investor, in the summer of 2021."
  - `d028` (d028#5): "Paradigm, a crypto venture capital firm that invested over $275 million in FTX."
  - `d026` (d026#1): "Robert Boroujerdi, managing director of the hedge fund Third Point, testified about his experience working with SBF and FTX, in a partnership that ultimately resulted in a $60 million investment"
  - `d018` (d018#0): "from backers that included Sequoia, Temasek, Tiger Global and dozens more."
- Left out of the gold list: K5, Modulo and Anthropic received FTX money; Genesis was a lender.
- Why this type: The investors are named in five articles from three outlets; no article lists them all.

**p15.** Which media outlets published at least one article whose title names both Taylor Swift and Travis Kelce? List all of the outlets.

- Gold answer: The Independent; Sporting News; CBSSports.com; Essentially Sports
- Evidence:
  - `d004` (d004#0, d004#1, d004#2): "Fans spot Travis Kelce wearing Taylor Swift-themed friendship bracelet before she attended his game"
  - `d011` (d011#0, d011#1, d011#2 ...): "FanDuel 'Prop Stars' Picks: Best bets for Travis Kelce & Taylor Swift-inspired props for Chiefs-Jets Week 4"
  - `d043` (d043#0, d043#1, d043#2 ...): "Taylor Swift-Travis Kelce timeline: Everything to know about rumored romance between pop star, Chiefs TE"
  - `d067` (d067#0, d067#1, d067#2 ...): "Is the Coverage on Taylor Swift and Travis Kelce’s Romance Nothing but Hype or a Pivotal Shift in NFL’s Century-Old Game Plan Towards Global Recognition?"
- Left out of the gold list: The Age (d000) names Swift but not Kelce in its title; The Independent (d121) likewise.
- Why this type: The answer is a list built from the titles and outlets of six articles; no single article contains it.

## Type 4 date / outlet

**p16.** According to The Sydney Morning Herald's market report published on December 5, 2023, to what percentage did the yield on the 10-year Treasury fall?

- Gold answer: 4.18
- Constraint: outlet The Sydney Morning Herald; from 2023-12-05 to 2023-12-05
- Evidence:
  - `d120` (d120#1): "The yield on the 10-year Treasury fell to 4.18 per cent from 4.26 per cent late on Monday"
- Why this type: The same outlet's October market report (d016) gives a different yield, so the date decides the answer.

**p17.** According to TechCrunch, and not other outlets, how much did the crypto investment firm Paradigm invest in FTX?

- Gold answer: 278 million
- Constraint: outlet TechCrunch; from - to -
- Evidence:
  - `d026` (d026#2): "That firm invested $278 million in FTX across 2021 and 2022"
- Why this type: CNBC (d028) gives a different figure (over $275 million), so the outlet decides the answer.

**p18.** In the Sporting News article published on October 2, 2023 about a Monday Night Football game, which team did the Seahawks beat?

- Gold answer: Giants
- Constraint: outlet Sporting News; from 2023-10-02 to 2023-10-02
- Evidence:
  - `d020` (d020#0): "the team turned in a dominant defensive effort en route to a 24-3 win over the Giants to wrap up Week 4 of the NFL season."
- Why this type: The same outlet covers another Seahawks Monday Night Football game (against the Eagles) on December 18 (d140), so the date decides the answer.

**p19.** In The Guardian's match report published on November 1, 2023, which team did Chelsea beat?

- Gold answer: Blackburn
- Constraint: outlet The Guardian; from 2023-11-01 to 2023-11-01
- Evidence:
  - `d082` (d082#0): "The Magpies will now face five-times winners Chelsea, who beat Championship Blackburn thanks to goals from Benoît Badiashile and Raheem Sterling at Stamford Bridge."
- Why this type: Another outlet reports another Chelsea match on December 6 (d123), so outlet and date select the right one.

**p20.** In TechCrunch articles published after December 1, 2023, which news publisher is reported to have filed a class action antitrust suit against Google?

- Gold answer: Helena World Chronicle
- Constraint: outlet TechCrunch; from 2023-12-02 to -
- Evidence:
  - `d135` (d135#0): "The case, filed by Arkansas-based publisher Helena World Chronicle, argues that Google “siphons off” news publishers’ content"
- Why this type: TechCrunch and The Verge report other antitrust cases against Google in October and November (d077, d087, d090, d098); the date range removes them.
