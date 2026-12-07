import json
import os
from datetime import date
from decimal import Decimal
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import streamlit as st

st.set_page_config(
    page_title="Trip Planner",
    page_icon="🌍",
    layout="wide",
)

with st.sidebar:
    st.title("🌍 Trip Planner")
    page = st.radio(
        "Navigation",
        ["Dashboard", "Trips"],
    )
    st.caption("Plan your trips together.")

if page == "Dashboard":
    st.title("Your travel dashboard")

    dashboard_api = os.environ.get(
        "API_BASE_URL", "http://127.0.0.1:8000"
    ).rstrip("/")

    st.button("Refresh dashboard")

    try:
        with urlopen(f"{dashboard_api}/api/trips/", timeout=10) as response:
            dashboard_trips = json.load(response)
    except HTTPError as exc:
        st.error(f"Could not load trips: {exc.code}.")
    except (URLError, TimeoutError):
        st.error("Could not connect to the trip service.")
    except (ValueError, UnicodeDecodeError):
        st.error("The trip service returned an unexpected response.")
    else:
        if not dashboard_trips:
            st.info("Create a trip from the Trips page to get started.")
        else:
            dashboard_trip = st.selectbox(
                "Choose a trip",
                options=dashboard_trips,
                format_func=lambda trip: f"{trip['name']} (#{trip['id']})",
                key="dashboard_trip",
            )
            dashboard_trip_id = dashboard_trip["id"]

            st.write(
                f"{dashboard_trip['destination']} · "
                f"{dashboard_trip['start_date']} to "
                f"{dashboard_trip['end_date']}"
            )

            try:
                with urlopen(
                    f"{dashboard_api}/api/trips/{dashboard_trip_id}/travelers",
                    timeout=10,
                ) as response:
                    dashboard_members = json.load(response)
            except HTTPError as exc:
                st.error(f"Could not load travelers: {exc.code}.")
            except (URLError, TimeoutError):
                st.error("Could not connect to the trip service.")
            except (ValueError, UnicodeDecodeError):
                st.error("The trip service returned an unexpected response.")
            else:
                st.metric("Travelers", len(dashboard_members))
                if dashboard_members:
                    st.dataframe(dashboard_members, hide_index=True)
                else:
                    st.info("No travelers have joined this trip yet.")
            st.subheader("Bookings")

            try:
                with urlopen(
                    f"{dashboard_api}/api/bookings/",
                    timeout=10,
                ) as response:
                    all_bookings = json.load(response)
            except HTTPError as exc:
                st.error(f"Could not load bookings: {exc.code}.")
            except (URLError, TimeoutError):
                st.error("Could not connect to the booking service.")
            except (ValueError, UnicodeDecodeError):
                st.error("The booking service returned an unexpected response.")
            else:
                trip_bookings = [
                    booking
                    for booking in all_bookings
                    if booking["trip_id"] == dashboard_trip_id
                ]
                booking_total = sum(
                    (Decimal(str(booking["cost"])) for booking in trip_bookings),
                    Decimal("0.00"),
                )
                st.metric("Total booked", f"€{booking_total:,.2f}")

                if trip_bookings:
                    st.dataframe(trip_bookings, hide_index=True)
                else:
                    st.info("No bookings for this trip yet.")


elif page == "Trips":
    st.title("Your trips")

    api_url = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

    st.button("Refresh trips")
    with st.form("create_trip"):
        st.subheader("Create a trip")
        name = st.text_input("Trip name")
        destination = st.text_input("Destination")
        start_date = st.date_input("Start date")
        end_date = st.date_input("End date")
        submitted = st.form_submit_button("Create trip")

    if submitted:
        if not name.strip() or not destination.strip():
            st.error("Enter a trip name and destination.")
        elif end_date < start_date:
            st.error("End date must be on or after start date.")
        else:
            payload = {
                "name": name.strip(),
                "destination": destination.strip(),
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            }
            request = Request(
                f"{api_url}/api/trips/",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            try:
                with urlopen(request, timeout=10) as response:
                    response.read()
            except HTTPError as exc:
                st.error(f"Could not create the trip. Server returned {exc.code}.")
            except URLError, TimeoutError:
                st.error(
                    "Could not confirm whether the trip was saved. "
                    "Refresh the trip list before trying again."
                )
            else:
                st.success("Trip created!")
    try:
        with urlopen(f"{api_url}/api/trips/", timeout=10) as response:
            trips = json.load(response)
    except HTTPError as exc:
        st.error(f"Could not load trips. The server returned {exc.code}.")
    except URLError, TimeoutError:
        st.error("Could not connect to the trip service. Please try again.")
    except ValueError, UnicodeDecodeError:
        st.error("The trip service returned an unexpected response.")
    else:
        if not trips:
            st.info("No trips yet. Create your first trip to get started.")
        else:
            st.dataframe(trips, hide_index=True)
            selected_trip = st.selectbox(
                "View trip summary",
                options=trips,
                format_func=lambda trip: f"{trip['name']} (#{trip['id']})",
            )

            trip_id = selected_trip["id"]

            try:
                with urlopen(
                    f"{api_url}/api/trips/{trip_id}/summary",
                    timeout=10,
                ) as response:
                    summary = json.load(response)
            except HTTPError as exc:
                st.error(f"Could not load the summary. Server returned {exc.code}.")
            except URLError, TimeoutError:
                st.error("Could not connect to the trip service.")
            except ValueError, UnicodeDecodeError:
                st.error("The trip service returned an unexpected response.")
            else:
                length_column, departure_column = st.columns(2)
                length_column.metric("Trip length (days)", summary["length_days"])
                departure_column.metric(
                    "Days until departure",
                    summary["days_until_departure"],
                )
            st.subheader("Travelers on this trip")

            try:
                with urlopen(
                    f"{api_url}/api/trips/{trip_id}/travelers",
                    timeout=10,
                ) as response:
                    members = json.load(response)
            except HTTPError as exc:
                st.error(f"Could not load travelers. Server returned {exc.code}.")
            except URLError, TimeoutError:
                st.error("Could not connect to the trip service.")
            except ValueError, UnicodeDecodeError:
                st.error("The trip service returned an unexpected response.")
            else:
                if members:
                    st.dataframe(members, hide_index=True)
                else:
                    st.info("No travelers have been added to this trip yet.")

            try:
                with urlopen(
                    f"{api_url}/api/travelers/",
                    timeout=10,
                ) as response:
                    all_travelers = json.load(response)
            except HTTPError as exc:
                st.error(f"Could not load available travelers: {exc.code}.")
            except URLError, TimeoutError:
                st.error("Could not connect to the traveler service.")
            except ValueError, UnicodeDecodeError:
                st.error("The traveler service returned an unexpected response.")
            else:
                if not all_travelers:
                    st.info("Create a traveler before adding them to a trip.")
                else:
                    with st.form(f"add_traveler_{trip_id}"):
                        selected_traveler = st.selectbox(
                            "Choose an existing traveler",
                            options=all_travelers,
                            format_func=lambda traveler: (
                                f"{traveler['name']} ({traveler['email']})"
                            ),
                        )
                        add_member = st.form_submit_button("Add to trip")

                    if add_member:
                        request = Request(
                            f"{api_url}/api/trips/{trip_id}/travelers",
                            data=json.dumps(
                                {"traveler_id": selected_traveler["id"]}
                            ).encode("utf-8"),
                            headers={"Content-Type": "application/json"},
                            method="POST",
                        )

                        try:
                            with urlopen(request, timeout=10) as response:
                                response.read()
                        except HTTPError as exc:
                            if exc.code == 409:
                                st.warning("This traveler is already on the trip.")
                            elif exc.code == 404:
                                st.error("The trip or traveler no longer exists.")
                            else:
                                st.error(f"Could not add traveler: {exc.code}.")
                        except URLError, TimeoutError:
                            st.error(
                                "Could not confirm the change. "
                                "Refresh the list before trying again."
                            )
                        else:
                            st.success(
                                "Traveler added! Click Refresh trips to update the list."
                            )

            with st.form(f"edit_trip_{trip_id}"):
                st.subheader("Edit this trip")
                edited_name = st.text_input("Trip name", value=selected_trip["name"])
                edited_destination = st.text_input(
                    "Destination", value=selected_trip["destination"]
                )
                edited_start = st.date_input(
                    "Start date",
                    value=date.fromisoformat(selected_trip["start_date"]),
                )
                edited_end = st.date_input(
                    "End date",
                    value=date.fromisoformat(selected_trip["end_date"]),
                )
                save_changes = st.form_submit_button("Save changes")

            if save_changes:
                if not edited_name.strip() or not edited_destination.strip():
                    st.error("Enter a trip name and destination.")
                elif edited_end < edited_start:
                    st.error("End date must be on or after start date.")
                else:
                    payload = {
                        "name": edited_name.strip(),
                        "destination": edited_destination.strip(),
                        "start_date": edited_start.isoformat(),
                        "end_date": edited_end.isoformat(),
                    }
                    request = Request(
                        f"{api_url}/api/trips/{trip_id}",
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="PUT",
                    )

                    try:
                        with urlopen(request, timeout=10) as response:
                            response.read()
                    except HTTPError as exc:
                        st.error(f"Could not update the trip: {exc.code}.")
                    except URLError, TimeoutError:
                        st.error(
                            "Could not confirm the update. "
                            "Refresh trips before trying again."
                        )
                    else:
                        st.success("Trip updated! Click Refresh trips to see changes.")
