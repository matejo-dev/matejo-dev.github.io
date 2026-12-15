---
layout: default
title: matejo-dev
---

I build tools that let an AI coding agent look inside a running program instead of guessing from the
source:

- **[PyVoyant](https://github.com/matejo-dev/PyVoyant)** diagnoses a running Python process: thread
  stacks even when it is hung, asyncio tasks, line probes that capture locals without pausing it, and
  an opt-in debugger. `pip install pyvoyant`
- **[ClrVoyant](https://github.com/matejo-dev/ClrVoyant)** is a headless .NET 8/9/10 debugger:
  breakpoints, stepping, variables, and the graph of in-flight async Tasks.
  `dotnet tool install -g ClrVoyant`

Both are MCP servers, MIT-licensed.

## Articles

<ul class="posts">
{% for post in site.posts %}
  <li><time datetime="{{ post.date | date_to_xmlschema }}">{{ post.date | date: "%Y-%m-%d" }}</time><a href="{{ post.url | relative_url }}">{{ post.title }}</a></li>
{% endfor %}
</ul>
