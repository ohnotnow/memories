I would like to create a simple app which lets me do something like `rem ordered some fancy olives - delivery due on the 5th`

Then use an LLM / vector db search / RAG so that the following is possible:

```sh
$ rem
> Hi!  Did your fancy olives arrive?
< Yes, they did!
> Great!
< How many times have I ordered then now?
> You've ordered them 3 times.
< Boy, do I like olives!
> Yep!
< What are my upcoming deliveries?
> Your next delivery is on the 5th - a jar of Malaysian spice paste!
```

I'm thinking this ought to be possible using a combination of an LLM via litellm and chromadb ?

