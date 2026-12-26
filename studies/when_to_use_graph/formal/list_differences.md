# Type 3: names that were checked against the gold lists

Two searches gave the names. In the first, the model read each of the 150 articles and named what belongs to each question (`model`).
In the second, we read every name that no list held, and searched for well-known members of closed categories (`own`; a few `own` names come from the first check).
Every name was checked in the text. `add` means gold, `optional` counts neither for nor against an answer, `reject` counts as wrong.
Generated from `questions.jsonl` by `render.py`.

## a641e41

Across all the articles, which video game streamers are named? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Tony the Tiger | d056 | optional | d056: "Remember the Tony the Tiger VTuber in August of 2022?" | a brand figure that appeared as a VTuber | own |
| Drake | d055 | optional | d055: "everyone was salivating over Drake and what his livestream appearance signaled" | a rapper who appeared on a stream | own |
| Snoop Dogg | d055 | reject | d055: "endorsed by celebrities like Snoop Dogg" | not said to stream | own |
| FaZe Clan | d055 | reject | d055: "FaZe Clan, a gaming lifestyle brand" | an organisation | own |

## a2895df

Across all the articles, which Major League Baseball teams are named? List all of them.

Not counted after the pattern search: Giants (NFL) and Rangers (NHL) are other teams; Dodger Stadium (d059) is a ground.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Miami Heat | d014 | reject | d014: "the naming rights for the Miami Heat’s home arena" | a basketball team | model |
| Toronto Blue Jays | d042 | add | d042: "the Toronto Blue Jays baseball team" | a team of this league | own |
| Cincinnati Reds | d046 | add | d046: "Cincinnati Reds: The state's MLB allegiances are a bit more split with the St. Louis Cardinals" | a team of this league | own |
| St. Louis Cardinals | d046 | add | d046: "Cincinnati Reds: The state's MLB allegiances are a bit more split with the St. Louis Cardinals" | a team of this league; the Cardinals of Louisville and Arizona in other articles are not | own |

Items the model missed, kept because of the quote:

- New York Yankees. d083: "In a hypothetical MLB matchup between the Yankees and the Red Sox, the Yankees are set as -1.5 favorites on the "run line" (baseball’s point spread)."

## a49a643

Across all the articles, which people are named as head coach of a team at the 2023 Rugby World Cup? List all of them.

No name differs.

## ad37f58

Across all the articles, which models of wireless headphones or earbuds are recommended as a deal? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Shokz OpenRun Pro | d039 | add | d039: "The Shokz OpenRun Pro is down to $125 for Prime Big Deal Days" | wireless headphones in a list of deals, like the other items | own |
| Logitech G535 | d039 | optional | d039: "If you’re looking for a wireless headset, the Logitech G535 is back down to $80" | a wireless gaming headset; not every reader counts it as headphones | own |
| HyperX Cloud Stinger 2 | d039 | optional | d039: "the HyperX Cloud Stinger 2, is on sale for $36" | gaming headphones in the same list; the text does not say if they are wireless | own |
| Beats Studio Buds | d036 | optional | d036: "the Studio Buds fit better than most buds" | the review names them inside the paragraph on another Beats model | own |
| Anker Soundcore Motion + | d039 | reject | d039: "Anker’s Soundcore Motion +" | a speaker | own |

Items the model missed, kept because of the quote:

- Sony WF-1000XM5. d039: "Sony WF-1000XM5"

## a6548f0

Across all the articles, which sports trophies or competitions that carry a person's name are mentioned? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Ashes | d147 | reject | d147: "Australia retained the Ashes" | not named after a person | model |
| Wills World Cup | d097 | optional | d097: "1996 Wills World Cup, against Sri Lanka" | named after a sponsor whose name comes from its founder | own |
| Benson & Hedges World Cup | d106 | optional | d106: "1992, Match 12, Benson & Hedges World Cup, Brisbane" | named after a sponsor whose name comes from its founders | own |
| Busch Light Clash | d092 | optional | d092: "NASCAR Cup Series Busch Light Clash" | named after a sponsor whose name comes from its founder | own |
| Prudential Cup | d097 | reject | d097: "the 1983 Prudential Cup in England" | the sponsor's name is not a person's, as with the Reliance Cup | own |
| Carabao Cup | d082 | reject | d082: "the quarter-finals of the Carabao Cup" | the sponsor's name is not a person's | own |
| Qatar Cup | d071 | reject | d071: "the inaugural and prestigious Qatar Cup" | named after a country | own |
| Commissioner's Trophy | d062 | reject | d062: "The Coomissioner’s Trophy was still legitimate" | named after an office, not a person | own |

Items the model missed, kept because of the quote:

- Webb Ellis Cup. d071: "“You don’t have the right today to worry about your mistakes,” Erasmus said before the Springboks sealed a stunning 32-12 victory over England to claim their third William Webb Ellis Cup."
- Stanley Cup. d113: "The three-time Stanley Cup champion has been on the market since the turn of the new season."
- Davis Cup. d143: "While Djokovic ended 2023 as world No.1 for an eighth time, faced several defeats by the younger rivals including Lorenzo Musetti (at the Monte-Carlo Masters), Holger Rune (at the Rome Masters), Carlos Alcaraz (in the Wimbledon final) and Jannik Sinner (in the ATP Finals group stage and the Davis Cup)."
- Heisman Trophy. d046: "Well known for 2013 Heisman winner Lamar Jackson, Louisville transitioned to the ACC in 2014 and the Cardinals have finished in the AP Top 25 seven times since 2004."

## ae5f43c

Across all the articles, which indoor sports arenas in the United States are named? List all of them.

Not counted after the pattern search: ABBA Arena (London, d057), Brighton Homes Arena (Brisbane, d060, d086).

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Kaseya Center | d014 | reject | d014: "the naming rights for the Miami Heat’s home arena" | the text does not give this name | model |
| MetLife Stadium | d020 | reject | d020: "MetLife Stadium" | an open-air football stadium | model |
| FTX arena | d079 | optional | d079: "the Bahamian prime minister was at the FTX arena" | a former name of the arena in Miami; the text does not say where it is | model |
| Sphere | d057 | reject | d057: "The Sphere does a similar thing" | a concert venue | own |
| Minute Maid Park | d062 | reject | d062: "center field at Minute Maid Park" | a baseball ground | own |

Items the model missed, kept because of the quote:

- AT&T Center. d067: "USA Today via Reuters May 15, 2021; San Antonio, Texas, USA; Phoenix Suns forward Torrey Craig (12) and San Antonio Spurs forward Keldon Johnson (3) fight for loose ball as Suns guards Devin Booker (1) and Chris Paul (3) look on in the third quarterat AT&T Center."
- Chase Center. d114: "In June of 2021, Jonathan Kuminga and Moses Moody sat on a stage on the Chase Center court, with then-GM Bob Myers to their left, as the Warriors introduced their newest first-round draft picks."

## a3711fa

Across all the articles, which people are reported to have died in 2022 or 2023? List all of them.

Not counted after the pattern search: Jeff Shiffrin died in 2020 (d085); Diana and Dodi Fayed in 1997 (d103); the dead of the Israel-Hamas war are not named.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Jeff Shiffrin | d085 | reject | d085: "before he passed away on February 2, 2020" | died in 2020 | model |
| Queen Elizabeth II | d103 | optional | d103: "Camilla would be queen seven months before Elizabeth’s death" | died in 2022, but the text gives no year | own |

Items the model missed, kept because of the quote:

- Wadea Al-Fayoume. d058: "Khan pointed to the fatal stabbing of Wadea Al-Fayoume, a Palestinian-American child whose death is being investigated as a hate crime."
- Mohamed Al-Fayed. d103: "However, following the Harrods owner’s death this year, biographer Tom Bower recalled in The Times how Al-Fayed “gleefully” showed him the photographs of Dodi and Diana and allegedly “revealed how he had rapidly bought a yacht suitable for his son’s seduction of her”."

## a3fd5cf

Across all the articles, which head coaches of NFL teams in the 2023 season are named? List all of them.

Not counted after the pattern search: Kellen Moore coaches the Chargers' offense (d041); Marvin Lewis is a former Bengals coach (d046).

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Jeff Brohm | d017 | reject | d017: "in its first season under coach Jeff Brohm" | coaches Louisville, a college team | model |
| Kirby Smart | d017 | reject | d017: "coach Kirby Smart and company shouldn't sleep on the Wildcats" | coaches Georgia, a college team | model |
| Marvin Lewis | d046 | reject | d046: "under Marvin Lewis with seven playoff appearances between 2005-15" | a former coach | model |
| Kellen Moore | d041 | reject | d041: "will be coaching the Chargers offense on Sunday" | not a head coach | own |

Items the model missed, kept because of the quote:

- Mike McDaniel. d041: "McDANIEL: Prefers to use two running backs from game to game, and in Miami's past three games there's been a relatively close split in carries between two backs (18 and 13 in Week 3, 8 and 7 in Week 4, 11 and 10 in Week 5)."

## aa73abb

Across all the articles, which companies are described as Chinese or as owned by a Chinese parent? List all of them.

Not counted after the pattern search: Hololive (d056) closed a Chinese division but is Japanese.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Apple | d009 | reject | d009: "Apple" | a US company | model |
| Epic Games | d087 | optional | d087: "Epic is 40 percent owned by Chinese company Tencent" | a US company with a Chinese part owner | own |
| Oppo | d098 | reject | d098: "Android smartphone makers (like Samsung or Oppo)" | the text does not say where the firm is from | own |
| OnePlus | d090 | reject | d090: "one agreement it had made with the OEM OnePlus" | the text does not say where the firm is from | own |
| Hoyoverse | d078 | reject | d078: "Honkai: Star Rail is Hoyoverse’s answer" | the text does not say where the firm is from | own |
| Anker | d039 | reject | d039: "Google, Samsung and Anker" | the text does not say where the firm is from | own |
| Hisense | d039 | reject | d039: "The Hisense U6K is one of the more affordable TVs" | the text does not say where the firm is from | own |
| Ecovacs | d034 | reject | d034: "Ecovacs’ newest flagship robot" | the text does not say where the firm is from | own |
| Ayaneo | d096 | reject | d096: "handhelds coming out of companies like Ayaneo, ASUS, Ayn, Logitech, Retroid and Razer" | the text does not say where the firm is from; the same holds for Ayn and Retroid | own |
| Riot Games | d078 | reject | d078: "Developer: Riot Games" | the text does not name an owner | own |
| Supercell | d132 | reject | d132: "Activision and Riot and Supercell had direct distribution plans" | the text does not name an owner | own |

Items the model missed, kept because of the quote:

- Baidu. d128: "One who took particular notice was Yu Kai, an AI researcher who had met Hinton at a research conference and had recently started working for Baidu, a giant Chinese internet company."

## a605253

Across all the articles, which universities outside the United States employ a professor, scientist or lecturer named in the text? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Stanford | d002 | reject | d002: "Stanford Deliberative Democracy Lab" | in the United States | model |
| Stanford University | d009 | reject | d009: "New research from Stanford University shows" | in the United States | model |
| Jon Copley | d006 | reject | d006: "says ocean explorer Jon Copley" | a person; the University of Southampton is on the list | model |
| Swee Ching Tan | d084 | reject | d084: "He’s a materials scientist at the National University of Singapore" | a person; the university is on the list | model |
| University of Oxford | d118 | reject | d118: "he was an undergraduate at the University of Oxford" | named for a student | own |
| CAPRISA | d117 | reject | d117: "Quarraisha Abdool Karim, CAPRISA" | a research centre, not a university | own |
| Australian Strategic Policy Institute | d148 | reject | d148: "technical specialist at the Australian Strategic Policy Institute" | a think tank | own |

Items the model missed, kept because of the quote:

- University of Southampton. d006: "professor of ocean exploration and science communication at the University of Southampton"
- National University of Singapore. d084: "He’s a materials scientist at the National University of Singapore."

## ae8d935

Across all the articles, what are the titles of the podcasts that come up? List all of them.

No name differs.

## a7ce8a2

Across all the articles, which wars that ended before the year 2000 are named? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Falklands War | d088 | optional | d088: "the Argentine surprise attack on Britain's Falkland Islands in 1982" | the text names the attack, not the war | own |
| Second Lebanon War | d088 | reject | d088: "relates to the Second Lebanon War" | fought in 2006 | own |
| Attack on Pearl Harbor | d088 | reject | d088: "the Japanese attack on the US naval base at Pearl Harbor in 1941" | an attack inside World War II, which is on the list | own |
| Holocaust | d118 | reject | d118: "the most terrible massacre since the Holocaust" | not a war | own |

Items the model missed, kept because of the quote:

- World War I. d078: "Set in a seemingly abandoned bunker that’s been sealed by explosions during World War I, your simple yet difficult task is to find an exit."
- World War II. d035: "Then there’s the first major European ground war since World War II in Ukraine, not to mention market crashes in 2008 and 2020 that recall the Great Depression itself."
- Vietnam War. d035: "Baby boomers lived through the civil rights movement and the Vietnam War."
- Yom Kippur War. d088: "After the Yom Kippur War, Israel pulled strongly in the direction of building military technological superiority, and this integrated well with the Israeli economy, which was gradually opening up to the world, and the computer revolution."
- Cold War. d008: "Set in Cold War-era West Berlin, Żuławski’s film stars Jurassic Park’s Sam Neill as Mark, a Russian spy who returns home to find that his wife, Anna (Isabelle Adjani), has left him and wants a divorce."
- Revolutionary War. d109: "Cranberry cultivation began in 1816 in Massachusetts, where Revolutionary War veteran Henry Hall found that covering cranberry bogs with sand fertilized the vines and retained water around their roots."

## a026b43

Across all the articles, which US judges are named as presiding over a court case? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Texas federal judge | d009 | reject | d009: "The Texas federal judge has added a requirement" | not named | model |
| Mathew Rosengart | d059 | reject | d059: "Spears’s attorney Mathew Rosengart" | an attorney | model |
| Kent Walker | d061 | reject | d061: "Kent Walker" | a Google executive, not a judge | model |

## a552bd0

Across all the articles, which newspapers are named as having published a report, a review or an interview? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Newsday | d067 | add | d067: "Knicks star Earl Monroe told Newsday" | a newspaper that is quoted for an interview | model |
| Miami Herald | d033 | optional | d033: "According to Michelle Kaufman of the Miami Herald" | the text cites a post by its reporter | model |
| iSport | d143 | optional | d143: "Pliskova told iSport" | the site of a Czech sports newspaper | model |
| The Athletic | d143 | optional | d143: "he told The Athletic" | a sports site that belongs to a newspaper | model |
| The New Yorker | d007 | reject | d007: "he did interviews, including with The New Yorker" | a magazine | model |
| People | d051 d059 | reject | d051: "she told People at the time" | a magazine | model |
| Variety | d059 | reject | d059: "said in a statement obtained by Variety" | a magazine | model |
| New York Magazine | d069 | reject | d069: "As New York Magazine reported" | a magazine | model |
| Time | d122 | reject | d122: "during a recent interview with Time" | a magazine | model |
| Wired | d061 | reject | d061: "Wired posted an opinion article" | a magazine | model |
| Entertainment Tonight | d051 d059 | reject | d051: "during an interview with Entertainment Tonight" | a television programme | model |
| ITV | d059 | reject | d059: "during an interview with ITV" | a television channel | model |
| CNBC | d009 d028 d032 d077 | reject | d077: "according to CNBC" | a television channel | model |
| CoinDesk | d014 | reject | d014: "after CoinDesk published a copy of Alameda’s balance sheet" | a news site | model |
| Bloomberg | d077 d098 | reject | d077: "reports Bloomberg" | a news agency | model |
| The Information | d077 | reject | d077: "per The Information" | a news site | model |
| 9to5Google | d132 | reject | d132: "Abner Li at 9to5Google" | a news site | model |
| Polygon | d132 | reject | d132: "misinterpreted a Polygon story" | a news site | model |
| The Verge | d069 d077 | reject | d069: "The Verge" | a news site | model |
| TechCrunch | d009 | reject | d009: "TechCrunch" | a news site | model |
| Axios | d009 | reject | d009: "Axios" | a news site | model |
| Futurism | d009 | reject | d009: "Futurism" | a news site | model |
| TMZ | d051 | reject | d051: "TMZ" | a news site | model |
| Las Vegas Review-Journal | d057 | optional | d057: "Credit: Las Vegas Review-Journal via AP" | only in a photo credit | own |
| The Denver Post | d122 | optional | d122: "Denver Post via Getty Images" | only in a photo credit | own |
| The Riverside Press-Enterprise | d030 | optional | d030: "The Riverside Press-Enterprise via Getty Images" | only in a photo credit | own |
| USA Today | d145 | optional | d145: "USA Today via Reuters" | only in a photo credit | own |
| L'Equipe | d040 | optional | d040: "France (L'Equipe Web)" | named only in a list of broadcasters | own |
| Globes | d088 | optional | d088: "tells "Globes."" | an outlet of the collection itself; it names itself as the paper that did the interview | own |
| Helena World Chronicle | d135 | optional | d135: "Helena World Chronicle, which owns and publishes two weekly newspapers in Arkansas" | a newspaper publisher that is named for its lawsuit, not for a report | own |
| Politico | d009 | reject | d009: "which owns Business Insider and Politico" | a news site; no report of it is named | own |
| The Daily Bugle | d081 | reject | d081: "Being a journalist at The Daily Bugle" | a newspaper in a video game | own |
| Bhekisisa | d117 | reject | d117: "recently told the South African news outlet Bhekisisa" | a news site | own |

Items the model missed, kept because of the quote:

- Daily Mail. d103: "“She told me she’d be on the yacht somewhere in the Mediterranean,” he told The Daily Mail in 2013."

## a00fc12

Across all the articles, which cryptocurrencies or crypto tokens are named? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Twitter | d007 | reject | d007: "If he wrote things on Twitter" | a social network | model |
| Worldcoin | d107 | optional | d107: "a biometric and cryptocurrency project" | a project that has a token; the text does not name the token | own |

## a8f8b30

Across all the articles, which athletes are reported to have an ankle injury in 2023? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Liam Paro | d116 | reject | d116: "Achilles" | an Achilles injury | model |

Items the model missed, kept because of the quote:

- Josh Sargent. d023: "Additionally, Josh Sargent is sidelined with a long-term ankle injury, while Daryl Dike is also out after tearing his Achilles."
- Johnny Cardoso. d023: "Johnny Cardoso had to pull out of the September camp due to an ankle injury"
- Trevor Lawrence. d126: "Although Ridley has produced of late, a brutal matchup against a Browns coverage unit that entered Week 13 allowing the second-fewest fantasy points per game (FPPG) to WRs raises a red flag, and it's only compounded by the loss of Trevor Lawrence (ankle)."

## a082af4

Across all the articles, what acts, regulations and directives made or proposed by the European Union come up by name? List all of them.

Not counted after the pattern search: Acts of the US, the UK, Australia and China.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| European Board for Digital Services | d044 | reject | d044: "an advisory body, called the European Board for Digital Services" | a body, not a law | model |
| Code of Practice on Disinformation | d002 | optional | d002: "voluntary Code of Practice on Disinformation" | a voluntary code, not an act, regulation or directive | own |
| Code of Conduct | d002 | optional | d002: "transform the Code of Practice into a Code of Conduct" | a planned voluntary code | own |
| Geneva Convention | d044 | reject | d044: "in line with standards established by the Geneva Convention" | an international treaty | own |
| WIPO Performances and Phonograms Treaty | d115 | reject | d115: "the WIPO Performances and Phonograms Treaty of 1996" | an international treaty | own |

## a6c5cd9

Across all the articles, which non-fiction books or memoirs published in 2023 are named? List all of them.

Not counted after the pattern search: Older books: Liar's Poker, Moneyball, The Big Short (d018), Ask an Ocean Explorer (d006), Diana Chronicles (d103).

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Liar's Poker | d018 | reject | d018: "his books include “Liar’s Poker,” “Moneyball” and “The Big Short”" | published before 2023 | model |
| Moneyball | d018 | reject | d018: "his books include “Liar’s Poker,” “Moneyball” and “The Big Short”" | published before 2023 | model |
| The Big Short | d018 | reject | d018: "his books include “Liar’s Poker,” “Moneyball” and “The Big Short”" | published before 2023 | model |

Items the model missed, kept because of the quote:

- Democracy in a Hotter Time. d015: "Democracy in a Hotter Time: Climate Change and Democratic Transformation, a multidisciplinary collection of subject matter experts"

## aa72b31

Across all the articles, which people are described as the current or former chief technology officer (CTO) of a company? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Arjun Venkataswamy | d066 | reject | d066: "explains Arjun Venkataswamy, senior product manager for Alexa Kids" | a product manager | model |

## ad9d9db

Across all the articles, which lawyers, prosecutors and judges are named as taking part in Sam Bankman-Fried's trial? List all of them.

Not counted after the pattern search: Josh Naftalis (d026), Christopher LaVigne and Hermine Wong (d007) comment from outside; John J. Ray III runs the bankrupt company; Can Sun was a witness.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| John J. Ray III | d007 | reject | d007: "What’s left of FTX is now being led by John J. Ray III" | runs the bankrupt company; no part in the trial | model |
| Josh Naftalis | d026 | reject | d026: "As former federal prosecutor Josh Naftalis told TechCrunch" | comments from outside the trial | model |
| Adam Yedidia | d079 | reject | d079: "had testified that he’d asked Bankman-Fried" | a witness, not a lawyer, prosecutor or judge | model |
| Can Sun | d026 | optional | d026: "FTX’s former general counsel Can Sun" | a lawyer, but at the trial Can Sun was a witness | own |
| Christopher LaVigne | d007 | reject | d007: "says Christopher LaVigne, a litigation partner" | comments from outside the trial | own |
| Hermine Wong | d007 | reject | d007: "says Hermine Wong, the former head of policy at Coinbase" | comments from outside the trial | own |
| Yesha Yadav | d007 | reject | d007: "asks Yesha Yadav, a law professor at Vanderbilt University" | comments from outside the trial | own |

## a7d2655

Across all the articles, which players are reported as suspended or banned from matches during 2023, in any sport? List all of them.

Not counted after the pattern search: Mel Tucker (d112) is a coach; Luhnow and Hinch (d062) were suspended in 2020 and are not players.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Jeff Luhnow | d062 | reject | d062: "MLB suspended the disgraced GM and the skipper for the 2020 season" | a manager, not a player; 2020 | model |
| A.J. Hinch | d062 | reject | d062: "MLB suspended the disgraced GM and the skipper for the 2020 season" | a manager, not a player; 2020 | model |
| Mel Tucker | d112 | reject | d112: "Tucker was promptly suspended before the school fired him" | a coach, not a player | model |
| Draymond Green | d114 | optional | d114: "Green (when he isn’t suspended) can still uncork vintage defensive performances" | was gold; the text only hints at a suspension | own |

Items the model missed, kept because of the quote:

- Tomas Aviles. d033: "Defender Tomas Aviles is back from suspension and starts in the three center-back system."
- Reece James. d123: "Ben Chilwell remains unavailable for Chelsea and Malo Gusto has been missing with a knee injury, but fellow defender Reece James is available again after suspension, as is Marc Cucurella."

## aef2195

Across all the articles, which firms are reported to have invested in FTX? List all of them.

No name differs.

## a822a54

Across all the articles, which companies are reported to have been bought by Microsoft, Google or OpenAI? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| OpenAI | d002 d137 | reject | d128: "Altman and OpenAI had formed a for-profit company under the original nonprofit" | Microsoft invested in it and did not buy it | model |
| Minecraft | d131 | optional | d131: "Microsoft-owned Minecraft" | a game; its developer Mojang is on the list | own |
| Fitbit | d073 | reject | d073: "fitness-tracking features powered by Fitbit" | no purchase is reported | own |
| Android | d063 | reject | d063: "Android co-founder Rich Miner" | no purchase is reported | own |
| YouTube | d128 | reject | d128: "the cat breakthrough on YouTube" | no purchase is reported | own |

Items the model missed, kept because of the quote:

- Rare. d048: "Gamers who grew up with the N64 will recall Microsoft's shock purchase of GoldenEye 007 developer Rare for $375m in 2002, who up until then had specialised in Nintendo games."
- Mojang. d048: "But modern players might be more familiar with Microsoft buying up Minecraft developer Mojang for $2.5bn in 2014 - meaning it owns the best-selling game of all time."
- LinkedIn. d128: "Microsoft had bought LinkedIn from Hoffman, an OpenAI board member."
- DeepMind. d128: "When Google bought DeepMind, it bought the whole thing."

## a6561ba

Across all the articles, at which US universities does a person described as a professor work in 2023? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Russ Tedrake | d013 | reject | d013: "CSAIL professor/Toyota Research Institute (TRI) VP Russ Tedrake" | a person; his laboratory belongs to MIT, which is optional because the text does not say so | model |
| Ken Goldberg | d013 | reject | d013: "UC Berkeley professor Ken Goldberg" | a person; his university is on the list | model |
| Kate Darling | d013 | reject | d013: "MIT’s Kate Darling will lead research" | a person who is not called a professor | model |
| Moungi Bawendi | d022 | reject | d022: "He’s a chemist at the Massachusetts Institute of Technology (MIT)" | a person; MIT is optional | model |
| Louis Brus | d022 | reject | d022: "He’s based at Columbia Univ" | a person; Columbia is optional | model |
| Luis Ceze | d108 | reject | d108: "University of Washington computer science professor and OctoML CEO" | a person; the university is on the list | model |
| University of California, San Francisco | d117 | optional | d117: "director of the University of California, San Francisco Center for AIDS Research" | she is called a director, not a professor | model |
| Albert Einstein College of Medicine | d117 | optional | d117: "a professor of medicine who now studies complications of HIV at the Albert Einstein College of Medicine" | a medical college; not every reader counts it as a university | model |
| UCLA | d117 | optional | d117: "co-director of UCLA's Center for HIV Identification" | the person is called a director, not a professor | own |
| Georgetown University | d107 | optional | d107: "Helen Toner of the Georgetown Center for Security and Emerging Technology" | the person is not called a professor | own |
| Carnegie Mellon University | d013 | reject | d013: "Raibert founded the lab at Carnegie Mellon University (CMU) in 1980" | a post of the past | own |
| Olin College | d013 | reject | d013: "transferring from MIT to Olin in 2001" | a post of the past | own |
| Texas A&M University | d109 | reject | d109: "Texas A&M University" | the author is a doctoral student | own |
| University of Denver | d085 | reject | d085: "two NCAA team titles with the University of Denver" | named for a student | own |

Items the model missed, kept because of the quote:

- University of Michigan. d049: "assistant professor of computer science and engineering at the University of Michigan"
- Arizona State University. d049: "“If you're just worried about somebody sitting there passively and looking at your data then a VPN is great,” Jed Crandall, an associate professor at Arizona State University, told Engadget."
- University of Washington. d108: "“Part of the frenzy around the future of OpenAI is due to too many startups over-relying on their proprietary models,” Luis Ceze, University of Washington computer science professor and OctoML CEO, told TechCrunch in an emailed statement."
- UC Berkeley. d013: "Peter Dilworth, artist Daniel Paluska, CSAIL professor/Toyota Research Institute (TRI) VP Russ Tedrake, UC Berkeley professor Ken Goldberg, Boston Dynamics CEO Rob Playter and Agility Robotics co-founder Jonathan Hurst, who was a visiting student"

## ab99253

Across all the articles, which car companies or brands of car come up? List all of them.

Not counted after the pattern search: Jerome Ford (d041) and Simone Ferrari (d029) are players.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Samsung | d087 | reject | d087: "every Samsung Galaxy phone" | a phone maker | model |
| Mustang | d092 | optional | d092: "in his Ford Mustang" | a model; its maker is on the list | own |
| F-150 | d092 | optional | d092: "But we sell more F-150s to NASCAR fans" | a model; its maker is on the list | own |
| Camaro | d145 | optional | d145: "Driving the #1 Chevrolet Camaro" | a model; its maker is on the list | own |
| Camry | d145 | optional | d145: "#11 Toyota Camry driver" | a model; its maker is on the list | own |

Items the model missed, kept because of the quote:

- Tesla. d107: "OpenAI started out as a nonprofit when it launched with financial backing from Tesla CEO Elon Musk and others."
- Audi. d085: "Opinion: Are New Rules by Skiing Federation Enough to Protect the Environment Amid Audi FIS Alpine Ski World Cup"

## a13f3a7

Across all the articles, which footballers (soccer) are reported to have taken a penalty kick during a match, whether they scored or missed? List all of them.

Not counted after the pattern search: Rugby penalty kickers are not footballers.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| LeBron James | d021 | reject | d021: "if you were to bet on LeBron James scoring over 15.5 points" | a basketball player | model |
| Giannis Antetokounmpo | d021 | reject | d021: "If you were to bet $50 on Giannis Antetokounmpo to have over 7.5 rebounds" | a basketball player | model |
| Scott McTominay | d123 | reject | d123: "It's a woeful penalty from Fernandes" | scored twice from open play; Bruno Fernandes took the penalty | model |
| James Ward-Prowse | d127 | reject | d127: "he hit the post, the rebound fell perfectly for the midfielder" | scored from open play | model |
| Yana Daniels | d080 | optional | d080: "Stanway handballed Daniels’ 83rd minute spot" | the sentence can be read as a penalty; it describes the shot that led to one | own |
| Andrew Redmayne | d099 | reject | d099: "Andrew Redmayne – who saved the decisive spot kick" | the goalkeeper; the taker is not named | own |

Items the model missed, kept because of the quote:

- Harry Kane. d012: "Bayern earned a 57th-minute penalty against the run of play for a handball and Kane cut the deficit with his eighth league goal."

## a7674bd

Across all the articles, which footballers (soccer) are reported to have scored two or more goals in one match in autumn 2023? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Hayley Miller | d060 | reject | d060: "captain Hayley Miller (two goals)" | Australian rules football, as with every "two goals" in d060 and d086 | own |

## a10dc42

Across all the articles, which American television programmes are named as having hosted, featured or interviewed one of the people in the news? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Access Hollywood | d047 | add | d047: "she added in an interview with Access Hollywood" | a US programme that interviewed Taylor Swift | model |
| Carpool Karaoke | d047 | optional | d047: "Perry confirmed the situation on James Corden's Carpool Karaoke" | a part of a talk show; not every reader counts it as a programme | model |
| Thursday Night Football | d043 | optional | d043: ""Thursday Night Football."" | a sports broadcast | model |
| Whose Line Is It Anyway? | d003 | optional | d003: "You got Whose Line Is It Anyway?’s Wayne Brady on Make Some Noise this season" | named as the show that a performer is known from | own |
| Make Some Noise | d003 | optional | d003: "You got Whose Line Is It Anyway?’s Wayne Brady on Make Some Noise this season" | a show of a streaming service that had a guest | own |
| Manningcast | d020 | optional | d020: "Week 4 also marks the return of the "Manningcast"" | a sports broadcast, like Monday Night Football | own |
| ABC News | d051 | reject | d051: "in a statement sent by her representative to ABC News" | a news organisation, not a programme | own |
| The Todd Show in the Morning | d047 | reject | d047: "New York radio's The Todd Show in the Morning" | a radio programme | own |
| Coronation Street | d064 | reject | d064: "played Gordon Clegg in Coronation Street" | a British programme | own |

## a4ffc2d

Across all the articles, which current or former presidents of the United States are named? List all of them.

Not counted after the pattern search: Grace Clinton and Jess Carter (d080) are footballers.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Larry Summers | d009 | reject | d009: "former U.S. Treasury Secretary Larry Summers" | a former Treasury Secretary | model |
| Al Gore | d134 | reject | d134: "former US vice president Al Gore" | a former vice president | model |

Items the model missed, kept because of the quote:

- Barack Obama. d088: "Four years after signing the study, former US President Barack Obama admitted that US intelligence had not correctly assessed the severity of the threat of large parts of Iraq and Syria being occupied by ISIS."
- Joe Biden. d018: "And lest you think Biden and the Democrats have their hands clean of SBF… think again: He also looked to back candidates on that side of the aisle."

## a87dbf5

Across all the articles, which cryptocurrency exchanges, lenders and trading firms other than FTX and Alameda are named? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| MobileCoin | d031 | reject | d031: "loss from an exploit in MobileCoin" | a token, not an exchange, lender or trading firm | model |
| Citibank | d079 | reject | d079: "Misplacing $900 million is a five-alarm fire even for Citibank" | a bank | model |
| Virgin Atlantic | d133 | reject | d133: "Virgin Atlantic" | an airline | model |
| Jane Street | d025 | optional | d025: "Jane Street, the high-frequency trading firm" | a trading firm, not said to trade cryptocurrency | own |
| Moomoo | d120 | optional | d120: "Moomoo market strategist Jessica Amir" | a trading platform, like Robinhood | own |
| K5 | d068 | reject | d068: "celebrity-connected venture firm K5" | a venture capital firm | own |
| CoinDesk | d014 | reject | d014: "after CoinDesk published a copy of Alameda’s balance sheet" | a news site | own |

Items the model missed, kept because of the quote:

- Modulo. d068: "A substantial chunk had been spent on various investments, including in the celebrity-connected venture firm K5, trading firm Modulo (co-founded by one of Bankman-Fried’s ex-girlfriends), and AI company Anthropic."

## ac50f0d

Across all the articles, which messaging apps or services are named? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| X/Twitter | d002 | reject | d002: "Twitter" | a social network | model |
| Snapchat | d009 | optional | d009: "including OkCupid, Kaito, Snapchat and Discord" | can be called a messaging app; the text does not say so | model |
| chat | d077 | reject | d077: "Google’s policy of deleting internal chat messages" | no product is named | model |
| Instagram | d098 | reject | d098: "calls on Facebook to sell Instagram and WhatsApp" | a social network | model |
| Instagram Threads | d131 | reject | d131: "Meta’s new app Instagram Threads" | a social network | model |
| Threads | d131 | reject | d131: "Threads, an Instagram app" | a social network | model |
| Skype | d008 | optional | d008: "a Skype call between a group of high school students" | a call service that also carries messages | own |
| Zoom | d018 | optional | d018: "what must have been a hell of a Zoom meeting" | a call service that also carries messages, like Skype | own |
| SuperChat | d009 | optional | d009: "a new AI chat app called SuperChat" | a chat app, but the user writes to a machine | own |

## af15a70

Across all the articles, which people are named as the current head coach or manager of a national football (soccer) team, including interim coaches? List all of them.

Not counted after the pattern search: Club managers; Jon Dahl Tomasson is a former Denmark forward and manages Blackburn.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Graham Arnold | d099 | add | d099: "In March last year Graham Arnold seemed a dead man walking – the Socceroos World Cup qualification campaign was lurching towards failure" | coach of Australia; missed by the pattern search | model |
| Frank Farina | d099 | reject | d099: "taking him clear of Frank Farina" | a former coach | own |
| Guus Hiddink | d099 | reject | d099: "first as an assistant to Farina and then Guus Hiddink" | a former coach | own |
| Ange Postecoglou | d127 | reject | d127: "Ange Postecoglou’s men were sitting pretty at 1-0 up" | coaches a club | own |

## a2f534d

Across all the articles, which analytics companies are cited for figures on how much an app or a website is used, downloaded or spent on? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Semrush | d069 | optional | d069: "according to Semrush, a company that provides keyword research and other popular SEO tools" | gives a number of searches, not the use of one website | own |
| Statista | d048 | optional | d048: "According to Statista, the firm raked in $5.89bn in 2022 from microtransactions, downloadable content and royalties" | was gold; gives the revenue of a games company, not of one app | own |
| Pew Research Center | d035 | optional | d035: "according to a 2021 Pew Research report" | was gold; a survey on what people feel when they use social media | own |
| StreamElements | d055 | optional | d055: "says StreamElements’ public relations director Chase" | comments on viewing numbers but gives no figure | own |
| Acumen Research | d009 | reject | d009: "assuming the rather optimistic prediction from Acumen Research comes true" | was gold; a forecast for a market, outside the narrower question | model |
| LSEG | d010 | reject | d010: "based on a survey of analysts by LSEG, formerly known as Refinitiv" | was optional; company results, outside the narrower question | model |
| Refinitiv | d010 | reject | d010: "based on a survey of analysts by LSEG, formerly known as Refinitiv" | was optional; company results, outside the narrower question | model |
| StreetAccount | d010 | reject | d010: "according to StreetAccount" | was optional; company results, outside the narrower question | model |
| American Psychological Association | d130 | reject | d130: "In a recent poll from the American Psychological Association" | was optional; a poll on stress, outside the narrower question | model |
| Gartner | d107 | reject | d107: "said Gartner analyst Arun Chandrasekaran" | was gold; a comment without figures, outside the narrower question | own |
| Forrester | d107 | reject | d107: "Forrester analyst Rowan Curran" | was gold; a comment without figures, outside the narrower question | own |
| PitchBook | d137 | reject | d137: "per PitchBook data" | money raised by a startup, outside the narrower question | own |
| Economist Intelligence Unit | d149 | reject | d149: "analyst at the Economist Intelligence Unit" | a comment on a war, outside the narrower question | own |
| Bankrate | d035 | reject | d035: "according to a Bankrate survey from July" | a survey on money worries, outside the narrower question | own |
| Fidelity | d035 | reject | d035: "One Fidelity survey backs this argument" | a survey on saving, outside the narrower question | own |
| Edelman | d035 | reject | d035: "according to a 2023 Edelman report" | a survey of workers, outside the narrower question | own |
| Jefferies | d010 | reject | d010: "Jefferies conducted a survey on U.S. consumer spending" | a survey on clothes, outside the narrower question | own |
| CME Group | d120 | reject | d120: "according to data from CME Group" | data on interest rates, outside the narrower question | own |
| Institute for the Study of War | d149 | reject | d149: "Analysts at the Institute for the Study of War" | a comment on a war, outside the narrower question | own |
| Royal United Services Institute | d149 | reject | d149: "defense analyst at the Royal United Services Institute" | a comment on a war, outside the narrower question | own |
| SlashNext | d009 | reject | d009: "According to a new report by SlashNext" | a count of phishing emails, outside the narrower question | own |
| Atomico | d137 | reject | d137: "VC firm Atomico’s annual deep dive into the funding landscape in Europe" | a report on funding, outside the narrower question | own |
| Civic Data | d148 | reject | d148: "Marketing and advisory agency Civic Data has issued a warning to its clients" | a warning on privacy, outside the narrower question | own |
| WhoScored | d033 | reject | d033: "the second-highest rated player by WhoScored" | ratings of players, outside the narrower question | own |
| OptaJoe | d127 | reject | d127: "OptaJoe (@OptaJoe)" | football numbers, outside the narrower question | own |

## a975325

Across all the articles, which athletes are reported to have a hamstring injury, including possible ones? List all of them.

No name differs.

Items the model missed, kept because of the quote:

- Tyler Adams. d023: "captain Tyler Adams remains sidelined with a frustrating long-term hamstring injury."
- Cameron Carter-Vickers. d023: "defender Cameron Carter-Vickers who only just made his debut for Celtic this season thanks to a hamstring injury."

## a65bcf7

Across all the articles, which web browsers are named? List all of them.

Not counted after the pattern search: "Operation Protective Edge" (d088, d118).

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Tor | d049 | add | d049: "options like the Tor browser may be a worthwhile alternative" | a web browser; missed by the first reading | model |
| Bing Search | d002 | reject | d002: "Bing Search" | a search engine | model |
| Google Search | d002 | reject | d002: "Google" | a search engine | model |
| Bing | d009 d077 | reject | d077: "get Bing into Apple’s default search" | a search engine | model |
| Web MIDI Browser | d142 | optional | d142: "There’s the iOS Web MIDI Browser" | a browser for one purpose | own |
| DuckDuckGo | d077 | optional | d077: "other search engine companies, like DuckDuckGo, Brave or Microsoft’s Bing" | named here as a search engine; it also has a browser of that name | own |
| Chrome OS | d087 | reject | d087: "current Android (and Chrome, and Chrome OS) boss Hiroshi Lockheimer" | an operating system | own |

Items the model missed, kept because of the quote:

- Microsoft Edge. d009: "But you can access GPT-4 for free through Microsoft’s Bing Chat in Microsoft Edge, Google Chrome and Safari web browsers."

## a237c41

Across all the articles, which US federal agencies or departments are named? List all of them.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| 60 Minutes | d018 | reject | d018: "In an interview broadcast yesterday on 60 Minutes" | a television programme | model |
| DARPA | d013 | add | d013: "he became a program manager at DARPA" | an agency of the Department of Defense | own |
| National Institutes of Health | d117 | add | d117: "the National Institutes of Health is supporting research" | an agency of the health department | own |
| US Patent and Trademark Office | d009 | add | d009: "petitioned the USPTO" | an agency of the Department of Commerce | own |
| Department of the Treasury | d009 | optional | d009: "former U.S. Treasury Secretary Larry Summers" | named only in the title of a former secretary; elsewhere the word stands for bonds | own |
| Voice of America | d118 | optional | d118: "by the Voice of America" | a broadcaster that is part of a federal agency | own |
| US European Command | d149 | optional | d149: "former deputy commander of the U.S. European Command" | a military command, not an agency or a department | own |
| US Army | d149 | optional | d149: "retired Army Lt. Gen. Stephen Twitty" | a military service, named only in a rank | own |
| US attorney's office for the Southern District of New York | d025 | optional | d025: "U.S. attorney for the Southern District of New York" | an office of the Department of Justice, which is on the list | own |
| Supreme Court | d019 | reject | d019: "the US Supreme Court made a pivotal decision" | a court | own |
| Congress | d115 | reject | d115: "The US Congress extended copyright protections" | the legislature | own |
| House Financial Services Committee | d014 | reject | d014: "a House Financial Services Committee hearing" | a committee of the legislature | own |
| Social Security | d019 | reject | d019: "Social Security number" | a kind of number; the agency is not named | own |
| EPA | d128 | reject | d128: "Credit: EPA" | a European photo agency | own |

Items the model missed, kept because of the quote:

- Food and Drug Administration. d073: "Both offer health and fitness-tracking features powered by Fitbit, allowing you to enjoy special features like FDA-cleared EKGs."
- National Security Agency. d032: "Former NSA director’s startup shutters: IronNet, a once-promising cybersecurity startup founded by a former NSA director, has shuttered and laid off its remaining staff following its collapse."
- Federal Reserve. d027: "Even before the Federal Reserve began hiking interest rates to fight inflation last year, pushing mortgage rates to a 23-year high this month, years of surging home prices left some experts warning that the housing market was a massive bubble ready to pop."

## a545bac

Across all the articles, which streaming services are named as showing a live sports event to viewers in the United States? List all of them.

Not counted after the pattern search: Optus Sport, OneSoccer and Stan Sport serve Australia or Canada.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Amazon | d043 | optional | d043: "games broadcast across all five networks (CBS, NBC, Fox, ESPN and Amazon)" | called a network; not called a streaming service | model |
| BetMGM | d019 | optional | d019: "is the only one that offers live streaming of NBA games" | a betting app that also streams games | own |
| CONCACAF Go | d104 | reject | d104: "available to stream via CONCACAF's Go app and YouTube channel" | named for viewers outside the United States, as are YouTube and OneSoccer | own |
| ESPN2 | d020 | reject | d020: "an alternate broadcast presentation on ESPN2" | a television channel | own |

## a1b57d9

Across all the articles, which people are named who were serving as a country's president or prime minister in autumn 2023? List all of them.

Not counted after the pattern search: Donald Trump, Bill Clinton and Tony Blair were out of office.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| Israel's prime minister | d037 | reject | d037: "Israel’s prime minister declaring “we are at war”" | not named here; Benjamin Netanyahu is on the list | model |
| Ali Khamenei | d037 | reject | d037: "Iran’s supreme leader, Ayatollah Khamenei" | neither president nor prime minister | own |

Items the model missed, kept because of the quote:

- Joe Biden. d018: "And lest you think Biden and the Democrats have their hands clean of SBF… think again: He also looked to back candidates on that side of the aisle."
- Benjamin Netanyahu. d088: "At the time of the completion of the fence, Prime Minister Benjamin Netanyahu, then in the opposition, referred mainly to the below-ground aspect, saying that "Any time Hamas terrorists have tried to penetrate the border settlements through the tunnels, they were terminated underground."
- Volodymyr Zelenskyy. d149: "Ukrainian President Volodymyr Zelenskyy said last week that the military had asked for up to 500,000 additional conscripts but said he needed to hear "more arguments" to support the sensitive and costly proposal."
- Isaac Herzog. d118: "He served as foreign media advisor for President Isaac Herzog for two years until May 2023 and has translated some 30 books from Hebrew to English."

## adc5832

Across all the articles, which referees of football (soccer) matches are named? List all of them.

No name differs.

## a006b7b

Across all the articles, which grounds outside England are mentioned by name as the venue of a soccer match? List all of them.

Not counted after the pattern search: English grounds; American football, rugby and cricket grounds.

| Name | Articles | Decision | Quote | Reason | Found by |
|---|---|---|---|---|---|
| AAMI Park | d099 | add | d099: "in Melbourne at AAMI Park on Thursday night" | ground of a World Cup qualifier of Australia | own |
| OL Stadium | d029 | reject | d029: "Luke McLaughlin at OL Stadium" | the match is rugby (quote from the byline) | own |
| Stade de France | d052 | reject | d052: "at the Stade de France after the final whistle" | the match is rugby | own |
| Heritage Bank Stadium | d086 | reject | d086: "Heritage Bank Stadium" | the match is Australian rules football, as at Ikon Park and GMHBA Stadium | own |

Items the model missed, kept because of the quote:

- GEODIS Park. d023: "Then, on October 17, the U.S. will travel to GEODIS Park in Nashville, Tennessee for a friendly against Ghana."
- San Siro. d012: "We lost a game at San Siro [to Sassuolo] that I don’t think we deserved but we conceded two goals from our errors, so we had to win today.”"
