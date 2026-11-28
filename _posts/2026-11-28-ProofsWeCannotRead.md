---
layout: single
author: Huijo
date: 2026-11-28
title: "Proofs We Can't Read Yet"
permalink: /proofs-we-cant-read-yet/
classes: wide
tags:
  - Math
  - Agents
excerpt: "AI may have proved the Riemann hypothesis, but the proof still has to be turned into something people can understand. I see a smaller version of that in my own work with coding agents."
ai_researched: false
---

This weekend I spent a few hours reading about the Riemann hypothesis and how Claude may have proved it. It started with a Lex Fridman podcast, a long conversation with mathematicians about how AI feels from inside math, academia, and the engineering work built on top of them. Two problems kept coming up: the Riemann hypothesis and Navier-Stokes. Both now have AI-assisted proofs that look like they might actually hold.

## One I knew, one I didn't

Navier-Stokes I know fairly well. I studied fluid dynamics and then advanced fluid dynamics, so I know what the equations say and why it's so hard to show that smooth solutions always exist.

The Riemann hypothesis was new to me, so I read up on it. It's about primes: how many primes there are below some very large number, and how far the real count drifts from the expected one. That question turns into one about the zeros of the zeta function in the complex plane, and the hypothesis says every non-trivial zero sits on the line where the real part is $1/2$. Okay. That part I could follow.

## How the proof was made

What got me was the process. [Levent Alpöge](https://www.scientificamerican.com/article/anthropic-mathematician-claims-to-prove-riemann-hypothesis-most-famous-problem-in-all-of-math/), a mathematician at Anthropic, released the proof as about 17 million lines of Lean. Nobody writes that much by hand. It only works because Lean can check every step, so Claude could write something, run the checker, and try again, over and over. As an AI engineer I get why it has to be built this way.

Alpöge's part was guidance. He said his first 650 ideas all failed. He kept going, coverage of the proof crept from 41% to 60%, and eventually the whole thing went through. So he understands the proof at a high level. The details were written by Claude (Fable), and I don't think he knows every step. I find that stunning, and a little strange: the proof is done and checked, and the hard part left is for humans to understand it.

## A smaller version in my own work

I recognize this from my job, at a much smaller scale. Some of what I work on is in domains that are new to me. I grill the agent (Claude, sometimes Codex), and when it asks me to pick one of three options I often don't know which is right. So I keep asking it to explain until I know enough to choose. I'm learning from the AI so that I can judge what the AI proposed. (That loop still feels slightly odd to me.)

Even after a project is finished, I still have to figure out how it works. These days I rarely start by reading the code. I ask for a diagram or a flow first and get the big picture from that. Going from freshly generated code up to the big picture just takes too long. Code I've maintained for years is different; I can read that directly.

More and more, I set the direction, fix the details that look off, and the AI builds everything else.

## Where I think this goes

For the next few months at least, I expect the split to look roughly like this. A person brings the motivation, starts the work, and sets a rough direction. The AI proposes a pile of follow-up directions and does the detailed work. Then the person picks and tunes among them.

That last step is where I worry. When an agent labels something "recommended", we tend to go with it, especially when we only half understand the problem. And when we have no clue at all, the only defense I know is to keep asking and digging until we do.

## What I'm waiting for

I want to see someone translate that Lean proof into something a person can read. And I wonder whether I could follow it with what I have: high school and college math, plus some advanced statistics. I don't know yet. I'd like to find out.
