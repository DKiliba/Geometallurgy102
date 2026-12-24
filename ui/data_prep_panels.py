"""Excel load helpers, table join, and saved cleaning recipes."""

from __future__ import annotations

import streamlit as st
import pandas as pd

from modules.prep_recipe import (
    apply_recipe,
    excel_sheet_names,
    join_tables,
    read_uploaded_table,
    recipe_from_json,
    recipe_to_json,
)

UPLOAD_TYPES = ["csv", "xlsx", "xls"]


def record_prep_step(step: dict) -> None:
    steps = list(st.session_state.get("prep_recipe_steps") or [])
    steps.append(step)
    st.session_state.prep_recipe_steps = steps


def _join_step_id(steps: list[dict]) -> str:
    return f"join_{sum(1 for step in steps if step.get('op') == 'join') + 1}"


def render_join_and_recipe(working: pd.DataFrame) -> None:
    st.markdown("---")
    st.subheader("Join a second table")
    st.caption("Upload another CSV or Excel file and join it on a chosen key. The joined table becomes the working table.")
    second = st.file_uploader("Second table", type=UPLOAD_TYPES, key="join_second_table")
    if second is not None:
        try:
            sheets = excel_sheet_names(second)
            sheet = 0
            if sheets:
                sheet = st.selectbox("Sheet in the second file", sheets, key="join_sheet")
            right = read_uploaded_table(second, sheet_name=sheet)
        except Exception as exc:
            st.error(f"Could not read the second table: {exc}")
            return
        st.dataframe(right.head(8), use_container_width=True)
        left_keys = st.multiselect("Key columns in the working table", list(working.columns), key="join_left_keys")
        right_keys = st.multiselect("Key columns in the second table", list(right.columns), default=left_keys, key="join_right_keys")
        how = st.selectbox("Join type", ["left", "inner", "right", "outer"], key="join_how")
        if st.button("Join tables", key="join_run") and left_keys:
            steps = list(st.session_state.get("prep_recipe_steps") or [])
            join_id = _join_step_id(steps)
            step = {
                "op": "join",
                "join_id": join_id,
                "right_name": second.name,
                "sheet": sheet,
                "left_on": left_keys,
                "right_on": right_keys or left_keys,
                "how": how,
            }
            last = steps[-1] if steps else None
            if last and last.get("op") == "join" and {k: last.get(k) for k in ("right_name", "sheet", "left_on", "right_on", "how")} == {
                k: step.get(k) for k in ("right_name", "sheet", "left_on", "right_on", "how")
            }:
                st.warning("That join is already the latest step. The working table was left unchanged.")
            else:
                try:
                    joined = join_tables(working, right, left_on=left_keys, right_on=right_keys or left_keys, how=how)
                except Exception as exc:
                    st.error(str(exc))
                else:
                    st.session_state.processed_df = joined
                    stored = dict(st.session_state.get("recipe_join_tables") or {})
                    stored[join_id] = right
                    st.session_state.recipe_join_tables = stored
                    record_prep_step(step)
                    st.success(f"Joined on {left_keys}. Working table is now {joined.shape[0]} rows by {joined.shape[1]} columns.")
                    st.dataframe(joined.head(10), use_container_width=True)

    st.markdown("---")
    st.subheader("Saved cleaning recipe")
    st.caption("The recipe records the cleaning and join steps from this session. Download it, then rerun it on a new upload.")
    steps = list(st.session_state.get("prep_recipe_steps") or [])
    if steps:
        st.dataframe(pd.DataFrame(steps), use_container_width=True)
        st.download_button(
            "Download recipe",
            recipe_to_json(steps),
            file_name="danalytica_recipe.json",
            mime="application/json",
            key="download_recipe",
        )
    else:
        st.info("No cleaning or join steps have been recorded yet.")

    recipe_file = st.file_uploader("Recipe file", type=["json"], key="recipe_upload")
    join_steps = []
    loaded_steps = None
    if recipe_file is not None:
        try:
            loaded_steps = recipe_from_json(recipe_file.getvalue().decode("utf-8"))
            join_steps = [step for step in loaded_steps if step.get("op") == "join"]
            st.write(f"Recipe contains {len(loaded_steps)} step(s).")
        except Exception as exc:
            st.error(f"Could not read the recipe: {exc}")
            loaded_steps = None

    join_uploads = {}
    for index, step in enumerate(join_steps):
        label = step.get("right_name") or step.get("join_id") or f"join {index + 1}"
        uploaded = st.file_uploader(
            f"Second table for join step {index + 1}: {label}",
            type=UPLOAD_TYPES,
            key=f"recipe_join_{index}_{step.get('join_id') or label}",
        )
        if uploaded is not None:
            try:
                sheet = step.get("sheet", 0)
                frame = read_uploaded_table(uploaded, sheet_name=sheet)
                join_uploads[step.get("join_id") or label] = frame
                if step.get("right_name"):
                    join_uploads.setdefault(step["right_name"], frame)
            except Exception as exc:
                st.error(f"Could not read {label}: {exc}")

    source = st.session_state.get("df")
    if st.button("Rerun recipe on the original upload", key="recipe_rerun"):
        steps_to_run = loaded_steps if loaded_steps is not None else steps
        if source is None:
            st.error("Upload a table first.")
        elif not steps_to_run:
            st.error("There is no recipe to rerun.")
        else:
            stored = dict(st.session_state.get("recipe_join_tables") or {})
            stored.update(join_uploads)
            try:
                result = apply_recipe(source, steps_to_run, join_tables_by_name=stored)
            except Exception as exc:
                st.error(str(exc))
            else:
                st.session_state.processed_df = result
                st.session_state.prep_recipe_steps = list(steps_to_run)
                st.success(f"Recipe rerun. Working table is {result.shape[0]} rows by {result.shape[1]} columns.")
                st.dataframe(result.head(10), use_container_width=True)
