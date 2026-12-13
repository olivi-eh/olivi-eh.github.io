title: Monospace: Why use fixed-width fonts in the modern world
description: A short introduction to monospace fonts and the kind of use cases they still excel at.
tags: technology
tags: typography
published: 2025-01-25
modified: 2026-12-12
template: blog
---

If you have ever used a computer, you likely have come across fonts before (like the classic Times New Roman or the infamous Comic Sans). But did you know fonts have been around for much longer than computers have? The concept of fonts dates from the 15th century, shortly after the invention of the [printing press](https://en.wikipedia.org/wiki/Printing_press).

Originally, fonts came in sets of individual physical molded letters made of cast iron (the French word for cast iron is... Fonte!) These metal pieces would then be placed on trays or railings to form words and sentences. The letters would then be inked, ready to be used as a sort of gigantic stamp for everything from newspapers to books.

Fonts differ by various characteristics: casing, boldness, ink traps, spacing, ligatures, kerning, and much more. Among these characteristics is whether the font's letters are of variable width (proportional to each letter) or of fixed width (equal width regardless of letter). The latter is called a fixed width font or a monospace font.

![Comparison of the same text set in a proportional font and in a monospace font](/static/images/monospace/proportional-vs-monospace.webp)
{caption: Comparison between variable width fonts and fixed width fonts. [Wikipedia](https://en.wikipedia.org/wiki/Monospaced_font#/media/File:Proportional-vs-monospace-v5.svg)}

Small disclaimer: the comparison tables in this post are on the wide side. On a phone you can scroll them sideways, but they're easiest to read in landscape mode or on a bigger screen.

## For code readability

All[^*] computer programmers use monospace fonts to write their code, where a mistake on one small character can make a whole lot of difference in the program output. Monospace fonts are generally designed to take out any ambiguity between similar-looking characters. Take a look at the following sets of characters and try to spot where ambiguity could occur.

| Proportional | Monospace |
| :- | :- |
| <span class="font-serif">0 / O / o<br>1 / l / I<br>cl / d<br>rn / m</span> | 0 / O / o<br>1 / l / I<br>cl / d<br>rn / m |

Additionally, monospace fonts make code appear less squished and more structured making it easier to parse.

| Proportional | Monospace |
| :- | :- |
| <span class="font-serif">if &lowbar;&lowbar;name&lowbar;&lowbar; == &apos;&lowbar;&lowbar;main&lowbar;&lowbar;&apos;:<br>&nbsp;&nbsp;&nbsp;&nbsp;pages_meta = process_notes()<br>&nbsp;&nbsp;&nbsp;&nbsp;generate_sitemap(pages_meta)<br>&nbsp;&nbsp;&nbsp;&nbsp;generate_rss(pages_meta)<br>&nbsp;&nbsp;&nbsp;&nbsp;generate_atom(pages_meta)</span> | if &lowbar;&lowbar;name&lowbar;&lowbar; == &apos;&lowbar;&lowbar;main&lowbar;&lowbar;&apos;:<br>&nbsp;&nbsp;&nbsp;&nbsp;pages_meta = process_notes()<br>&nbsp;&nbsp;&nbsp;&nbsp;generate_sitemap(pages_meta)<br>&nbsp;&nbsp;&nbsp;&nbsp;generate_rss(pages_meta)<br>&nbsp;&nbsp;&nbsp;&nbsp;generate_atom(pages_meta) |

[^*]: Do you write code and use a proportional font? Please reach out to me, I would love to hear about it!

## For making art

Interestingly enough, monospace fonts also have use in the creation of arts. Take the tablature for the first few iconic guitar notes of [Smoke on the Water by Deep Purple](https://www.youtube.com/watch?v=Q2FzZSBD5LE). Which type of font do you think is more readable for a guitar player learning a new song?

| Proportional | Monospace |
| :- | :- |
| <span class="font-serif" role="img" aria-label="Guitar tablature for the opening riff of Smoke on the Water, in a proportional font">e&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;<br>B&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;<br>G&vert;&dash;&dash;&dash;&dash;&dash;3&dash;&dash;&dash;5&dash;&dash;&dash;&dash;&dash;&dash;&vert;&dash;&dash;&dash;3&dash;&dash;&dash;6&dash;5&dash;&dash;&dash;&dash;&dash;&dash;&vert;<br>D&vert;&dash;5&dash;&dash;&dash;3&dash;&dash;&dash;5&dash;&dash;&dash;&dash;5&dash;&vert;&dash;&dash;&dash;3&dash;&dash;&dash;6&dash;5&dash;&dash;&dash;&dash;&dash;&dash;&vert;<br>A&vert;&dash;5&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;5&dash;&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;<br>E&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;</span> | <span role="img" aria-label="Guitar tablature for the opening riff of Smoke on the Water, in a monospace font">e&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;<br>B&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;<br>G&vert;&dash;&dash;&dash;&dash;&dash;3&dash;&dash;&dash;5&dash;&dash;&dash;&dash;&dash;&dash;&vert;&dash;&dash;&dash;3&dash;&dash;&dash;6&dash;5&dash;&dash;&dash;&dash;&dash;&dash;&vert;<br>D&vert;&dash;5&dash;&dash;&dash;3&dash;&dash;&dash;5&dash;&dash;&dash;&dash;5&dash;&vert;&dash;&dash;&dash;3&dash;&dash;&dash;6&dash;5&dash;&dash;&dash;&dash;&dash;&dash;&vert;<br>A&vert;&dash;5&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;5&dash;&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;<br>E&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&dash;&vert;</span> |

Monospace can also be used for a graphic design technique called ASCII art (named so for its constrained usage of the [95 printable characters](https://en.wikipedia.org/wiki/ASCII#Character_set) contained in the American Standard Code for Information Interchange). Monospace fonts allow the art to have a deterministic and grid-like look of characters. Below is one of many examples you can find on the [ASCII Art Archive](https://www.asciiart.eu/).

```
Art by Joan G. Stark

         wWWWw               wWWWw
   vVVVv (___) wWWWw         (___)  vVVVv
   (___)  ~Y~  (___)  vVVVv   ~Y~   (___)
    ~Y~   \|    ~Y~   (___)    |/    ~Y~
    \|   \ |/   \| /  \~Y~/   \|    \ |/
   \\|// \\|// \\|/// \\|//  \\|// \\\|///
jgs^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
```

## For computing numbers

In fields of science and mathematics (including adjacent fields like economics and finances), monospace fonts prevent the misalignment of numbers, which reduces the rate of mistakes and speeds up readability of numbers. Proportional fonts[^*] have the downside of quickly misaligning large numbers (especially when they contain lots of 1's which have a narrow width).

| Proportional | Monospace |
| :- | :- |
| <span class="font-serif">&nbsp;&nbsp;36,000<br>+111,107<br>--------<br>&nbsp;147,107</span> | &nbsp;&nbsp;36,000<br>+111,107<br>--------<br>&nbsp;147,107 |

In biochemistry, monospace fonts are useful to quickly parse [nucleic acid sequences](https://en.wikipedia.org/wiki/Nucleic_acid_sequence), making pairs align together in a deterministic manner. Below is one such example (don't read too much into it, it doesn't map to anything).

| Proportional | Monospace |
| :- | :- |
| <span class="font-serif">TCCTGATACCGTATTC<br>GAATAAGCCGAAGCTG<br>ATGCGTAGCTAGCTAG</span> | TCCTGATACCGTATTC<br>GAATAAGCCGAAGCTG<br>ATGCGTAGCTAGCTAG |

[^*] **Edit**: I've been told by a reader that a number of proportional fonts such as Calibri and Verdana do use constant-width digits to prevent misalignments. Thanks, Klaus!

## Or just because it looks nice!

Finally you may simply find, like me, that monospace fonts are aesthetically pleasing, and that's very valid! Regardless of the domain, you can see that still today, monospace fonts have tons of room to shine.

What about you? Do you use monospace in your day-to-day life? Do you have a favourite monospace font?[^*]

[^*]: These days, I tend to keep coming back to a series of fonts called [Monaspace](https://monaspace.githubnext.com/).
