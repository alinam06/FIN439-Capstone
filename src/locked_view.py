"""Separate UI for the student's Locked Changed-Input Record."""

import json

import streamlit as st

from src.locked_record import INPUTS, LOCK_PATH, OUTCOMES, execute_locked_run, input_values, lock_prediction, validate_lock


def locked_record_view(case):
    state = st.session_state
    st.subheader("Locked Changed-Input Record")
    st.write("Use this workflow only for the official experiment. Write the prediction independently with AI off. "
             "Do not preview or calculate the designated change in the Scenario Laboratory.")
    st.caption("This workflow uses the reproducible January default case and changes exactly one input.")
    field = st.selectbox("Input to change", INPUTS, format_func=lambda key: INPUTS[key][0], width=360)
    label, unit, low, high = INPUTS[field]
    old = input_values(case)[field]
    with st.form(f"lock-form-{field}"):
        left, right = st.columns(2)
        left.caption(f"Current input: {old:.6g} {unit}")
        new = left.number_input(f"New value ({unit})", min_value=low, max_value=high,
                                value=None, format="%.4f")
        metric = right.selectbox("Financial outcome you predict", OUTCOMES, index=None,
                                 format_func=lambda key: f"{OUTCOMES[key][0]} ({OUTCOMES[key][1]})")
        direction = left.selectbox("Expected direction", ("Increase", "Decrease", "No material change"), index=None)
        magnitude = right.number_input("Approximate magnitude in the selected outcome’s units",
                                       value=None, min_value=0., format="%.4f")
        rationale = st.text_area("Your financial rationale", max_chars=2500)
        decision = st.text_area("Your expected effect on the investment decision", max_chars=2500)
        ai_off = st.checkbox("I authored this independently with AI off and have not run the designated change.")
        if st.form_submit_button("Lock my prediction"):
            try:
                state.locked_student_prediction = lock_prediction(
                    case, ai_off=ai_off, field=field, new=new, metric=metric, direction=direction,
                    magnitude=magnitude, rationale=rationale, decision=decision)
            except ValueError as error:
                st.error(str(error))
    if lock := state.get("locked_student_prediction"):
        st.code(lock["sha256"], language=None)
        st.download_button("Download locked prediction", json.dumps(lock, indent=2, ensure_ascii=False) + "\n",
                           file_name=LOCK_PATH.split("/")[-1], mime="application/json")
    st.write(f"Commit the downloaded bytes as `{LOCK_PATH}`, then push that commit to GitHub before running. "
             "Keep the downloaded file and the resulting GitHub commit permalink. The local hash only checks integrity.")
    uploaded = st.file_uploader("Upload the exact committed prediction", type="json", key="official-lock-upload")
    parsed = None
    if uploaded:
        try:
            parsed = validate_lock(uploaded.getvalue(), case)
        except ValueError as error:
            st.error(str(error))
        else:
            st.caption(f"Lock recognized · {parsed['locked_at_utc']} · {parsed['sha256'][:12]}")
    with st.form("official-lock-execution"):
        commit = st.text_input("Full GitHub commit SHA", max_chars=40)
        branch = st.text_input("Branch on GitHub", value="main", max_chars=101)
        confirmed = st.checkbox("The prediction is committed on GitHub and I am ready to run the official change.")
        if st.form_submit_button("Verify GitHub and run designated change", disabled=parsed is None):
            if not confirmed:
                st.warning("Confirm the pre-run GitHub commitment before continuing.")
            elif state.get("official_locked_result", {}).get("prediction", {}).get("sha256") == parsed["sha256"]:
                st.info("This prediction already has a result in this session.")
            else:
                try:
                    state.official_locked_result = execute_locked_run(case, uploaded.getvalue(), commit.strip(), branch.strip())
                except (ValueError, ArithmeticError) as error:
                    st.error(str(error))
    result = state.get("official_locked_result")
    if result and parsed and result["prediction"]["sha256"] == parsed["sha256"]:
        prediction, comparison = result["prediction"]["prediction"], result["comparison"]
        before, after = result["before"], result["after"]
        st.subheader("Prediction compared with actual result")
        st.write(f"**{OUTCOMES[prediction['metric']][0]}** moved from {before[prediction['metric']]:,.4g} to "
                 f"{after[prediction['metric']]:,.4g} {comparison['unit']}.")
        st.write(f"Expected {prediction['direction'].lower()} by approximately {prediction['magnitude']:g}. "
                 f"Actual {comparison['direction'].lower()}, signed change {comparison['signed_delta']:+,.4g}. "
                 f"Direction {'matched' if comparison['direction_matches'] else 'differed'}; "
                 f"difference from predicted magnitude {comparison['magnitude_error']:+,.4g} {comparison['unit']}.")
        st.write("**Your expected decision effect**")
        st.text(prediction["decision"])
        st.write(f"**Actual investment action** · {before['investment_action']} → {after['investment_action']}. "
                 f"Modeled eligible weight {before['eligible_pp']:.2f}% → {after['eligible_pp']:.2f}%.")
        st.write(f"Valuation screen: {'pass' if before['valuation_passes'] else 'fail'} → "
                 f"{'pass' if after['valuation_passes'] else 'fail'}. "
                 f"Portfolio limits after the change: {', '.join(after['failed_limits']) or 'none breached'}.")
        st.caption(f"System use: {after['system_use']}. Independent review is still required.")
        st.download_button("Download result and commitment evidence", json.dumps(result, indent=2, ensure_ascii=False),
                           "locked-changed-input-result.json", "application/json")
