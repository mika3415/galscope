def calculate_scores(questions, answers):
    """
    计算用户的六维偏好画像。
    每个维度独立计算，不把不同维度混在一起。
    """

    total_scores = {}
    counts = {}

    for question in questions:
        qid = question["id"]

        if question["type"] != "single":
            continue

        answer = answers.get(qid)

        if answer is None:
            continue

        for option in question["options"]:

            if option["id"] == answer:

                for dimension, score in option.get("scores", {}).items():

                    total_scores[dimension] = (
                        total_scores.get(dimension, 0) + score
                    )

                    counts[dimension] = (
                        counts.get(dimension, 0) + 1
                    )

                break

    results = {}

    for dimension, total in total_scores.items():

        results[dimension] = round(
            total / counts[dimension]
        )

    return results