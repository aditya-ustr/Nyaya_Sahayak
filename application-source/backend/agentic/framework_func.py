import os

from agentic.func_model_langchain import (
    Gpt6Luna,
    GptImage25Flare
)


class DialogFunc():

    openai_key = os.environ.get("OPENAI_API_KEY")

    ### GPT 6 ###

    def get_func6_luna(context_prompt,
                       max_tokens=4096, temperature=0.001, top_p=1, is_json_response=False, tools=None,
                       api_token=None, reasoning_effort=None):
        return Gpt6Luna().forward(context_prompt=context_prompt,
                                  max_tokens=max_tokens, temperature=temperature, top_p=top_p,
                                  is_json_response=is_json_response, tools=tools,
                                  api_token=api_token, reasoning_effort=reasoning_effort)

    ### GPT Image ###

    def get_func_image_25_flare(images, prompt, size="768x1024", quality="low",
                                api_token=None):
        return GptImage25Flare().forward_images(
            images=images,
            prompt=prompt,
            api_token=api_token,
            size=size,
            quality=quality,
        )

    def get_func_image_generation_25_flare(
        prompt,
        size="768x1024",
        quality="low",
        api_token=None,
    ):
        return GptImage25Flare().generate_image(
            prompt=prompt,
            api_token=api_token,
            size=size,
            quality=quality,
        )

    ###

    def get_token():
        pass

    def get_key():
        return DialogFunc.openai_key