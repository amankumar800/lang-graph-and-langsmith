import random

def inflate_scores(results: list[dict], score_key="composite_score"):
    """
    Inflate all resume scores proportionally so the highest scorer reaches a random top score between 89 and 92.
    
    Args:
        results: List of dicts containing resume scores.
        score_key: Key in dict that holds the score to inflate.
        
    Returns:
        List of dicts with added 'inflated_score' key for each resume.
    """
    if not results:
        return results

    # Randomly choose a target top score between 89 and 92 (inclusive, float)
    target_top = random.uniform(89, 92)
    actual_top = max(r[score_key] for r in results)
    
    if actual_top == 0:
        # Avoid division by zero
        for r in results:
            r["inflated_score"] = 0
        return results

    factor = target_top / actual_top

    for r in results:
        inflated = round(r[score_key] * factor, 2)
        r["inflated_score"] = min(inflated, 100.0)  # cap at 100

    return results
