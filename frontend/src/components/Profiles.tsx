import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import {
	activateProfile,
	createProfile,
	deleteProfile,
	errorMessage,
	fetchProfiles,
	updateProfile,
	type ProfileRequest,
	type ProfileResponse,
} from "../api";
import styles from "./Profiles.module.css";

const LOAD_ERROR_TEXT = "Could not load profiles.";
const SAVE_ERROR_TEXT = "Could not save the profile.";
const DELETE_ERROR_TEXT = "Could not delete the profile.";
const ACTIVATE_ERROR_TEXT = "Could not activate the profile.";
const KEEP_KEY_HINT = "Leave empty to keep the current key.";

const LEVELS = ["beginner", "intermediate", "advanced", "proficient", "fluent"];

interface ProfileFormValues {
	name: string;
	target_lang: string;
	native_lang: string;
	direction: string;
	level: string;
	lookup_url: string;
	chat_model: string;
	voice: string;
	ai_url: string;
	ai_key: string;
	llm_timeout: string;
}

interface ProfileFormState {
	profileId: number | null;
	values: ProfileFormValues;
}

interface ProfileField {
	field: keyof ProfileFormValues;
	label: string;
	type?: "text" | "password" | "number";
	options?: string[];
}

const PROFILE_FIELDS: ProfileField[] = [
	{ field: "name", label: "Name" },
	{ field: "target_lang", label: "Target language" },
	{ field: "native_lang", label: "Native language" },
	{ field: "direction", label: "Direction", options: ["ltr", "rtl"] },
	{ field: "level", label: "Level", options: LEVELS },
	{ field: "lookup_url", label: "Lookup URL" },
	{ field: "chat_model", label: "Chat model" },
	{ field: "voice", label: "Voice" },
	{ field: "ai_url", label: "AI URL" },
	{ field: "ai_key", label: "API key", type: "password" },
	{ field: "llm_timeout", label: "LLM timeout (seconds)", type: "number" },
];

const EMPTY_FORM_VALUES: ProfileFormValues = {
	name: "",
	target_lang: "es",
	native_lang: "en",
	direction: "ltr",
	level: "intermediate",
	lookup_url: "https://translate.google.com/?sl=auto&tl=en&op=translate&text={word}",
	chat_model: "gemma4",
	voice: "default",
	ai_url: "",
	ai_key: "",
	llm_timeout: "300",
};

function formValuesFromProfile(profile: ProfileResponse): ProfileFormValues {
	return {
		name: profile.name,
		target_lang: profile.target_lang,
		native_lang: profile.native_lang,
		direction: profile.direction,
		level: profile.level,
		lookup_url: profile.lookup_url,
		chat_model: profile.chat_model,
		voice: profile.voice,
		ai_url: profile.ai_url,
		ai_key: "",
		llm_timeout: String(profile.llm_timeout),
	};
}

function requestFromForm(values: ProfileFormValues): ProfileRequest {
	const payload: ProfileRequest = {
		name: values.name.trim(),
		target_lang: values.target_lang.trim(),
		native_lang: values.native_lang.trim(),
		direction: values.direction,
		level: values.level,
		lookup_url: values.lookup_url.trim(),
		chat_model: values.chat_model.trim(),
		voice: values.voice.trim(),
		ai_url: values.ai_url.trim(),
	};
	const timeout = values.llm_timeout.trim();
	if (timeout !== "") {
		payload.llm_timeout = Number(timeout);
	}
	if (values.ai_key !== "") {
		payload.ai_key = values.ai_key;
	}
	return payload;
}

export default function Profiles() {
	const [profiles, setProfiles] = useState<ProfileResponse[] | null>(null);
	const [error, setError] = useState<string | null>(null);
	const [form, setForm] = useState<ProfileFormState | null>(null);
	const [pendingDeleteId, setPendingDeleteId] = useState<number | null>(null);
	const [busy, setBusy] = useState(false);
	const confirmDeleteRef = useRef<HTMLButtonElement>(null);

	useEffect(() => {
		let cancelled = false;
		fetchProfiles()
			.then((loaded) => {
				if (!cancelled) {
					setProfiles(loaded);
				}
			})
			.catch((loadError: unknown) => {
				if (!cancelled) {
					setError(errorMessage(loadError, LOAD_ERROR_TEXT));
				}
			});
		return () => {
			cancelled = true;
		};
	}, []);

	useEffect(() => {
		if (pendingDeleteId !== null) {
			confirmDeleteRef.current?.focus();
		}
	}, [pendingDeleteId]);

	const handleAdd = () => {
		setError(null);
		setPendingDeleteId(null);
		setForm({ profileId: null, values: EMPTY_FORM_VALUES });
	};

	const handleEdit = (profile: ProfileResponse) => {
		setError(null);
		setPendingDeleteId(null);
		setForm({ profileId: profile.id, values: formValuesFromProfile(profile) });
	};

	const handleFieldChange = (field: keyof ProfileFormValues, value: string) => {
		setForm((current) =>
			current === null
				? null
				: { ...current, values: { ...current.values, [field]: value } },
		);
	};

	const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
		event.preventDefault();
		if (form === null || busy) {
			return;
		}
		const profileId = form.profileId;
		const payload = requestFromForm(form.values);
		setBusy(true);
		setError(null);
		const saving =
			profileId === null ? createProfile(payload) : updateProfile(profileId, payload);
		saving
			.then((saved) => {
				setProfiles((current) => {
					const list = current ?? [];
					if (profileId === null) {
						const others = saved.is_active
							? list.map((profile) => ({ ...profile, is_active: false }))
							: list;
						return [...others, saved];
					}
					return list.map((profile) => (profile.id === saved.id ? saved : profile));
				});
				setForm(null);
			})
			.catch((saveError: unknown) => {
				setError(errorMessage(saveError, SAVE_ERROR_TEXT));
			})
			.finally(() => {
				setBusy(false);
			});
	};

	const handleActivate = (profileId: number) => {
		if (busy) {
			return;
		}
		setBusy(true);
		setError(null);
		activateProfile(profileId)
			.then((activated) => {
				setProfiles((current) =>
					(current ?? []).map((profile) =>
						profile.id === activated.id
							? activated
							: { ...profile, is_active: false },
					),
				);
			})
			.catch((activateError: unknown) => {
				setError(errorMessage(activateError, ACTIVATE_ERROR_TEXT));
			})
			.finally(() => {
				setBusy(false);
			});
	};

	const handleDelete = (profileId: number) => {
		if (busy) {
			return;
		}
		setBusy(true);
		setError(null);
		deleteProfile(profileId)
			.then((remaining) => {
				setProfiles(remaining);
				setPendingDeleteId(null);
				setForm((current) => (current?.profileId === profileId ? null : current));
			})
			.catch((deleteError: unknown) => {
				setError(errorMessage(deleteError, DELETE_ERROR_TEXT));
			})
			.finally(() => {
				setBusy(false);
			});
	};

	return (
		<main className={`page ${styles["profiles"]}`}>
			<h1>Profiles</h1>
			<p className={styles["profiles-error"]} aria-live="polite">
				{error ?? ""}
			</p>
			{form !== null ? null : profiles === null ? (
				<p>Loading...</p>
			) : (
				<>
					<button type="button" className={styles["profiles-add"]} onClick={handleAdd}>
						Add profile
					</button>
					{profiles.length === 0 ? (
						<p className={styles["profiles-empty"]}>No profiles yet.</p>
					) : (
						<ul className={styles["profiles-list"]}>
							{profiles.map((profile) => (
								<li key={profile.id} className={styles["profile-item"]}>
									<div className={styles["profile-heading"]}>
										<h2 className={styles["profile-name"]}>{profile.name}</h2>
										{profile.is_active ? (
											<span className={styles["profile-active"]}>Active</span>
										) : null}
									</div>
									<dl className={styles["profile-details"]}>
										<dt>Languages</dt>
										<dd>
											{profile.target_lang} ⇒ {profile.native_lang}
										</dd>
										<dt>Direction</dt>
										<dd>{profile.direction}</dd>
										<dt>Level</dt>
										<dd>{profile.level}</dd>
										<dt>Lookup URL</dt>
										<dd>{profile.lookup_url}</dd>
										<dt>Chat model</dt>
										<dd>{profile.chat_model}</dd>
										<dt>Voice</dt>
										<dd>{profile.voice}</dd>
										<dt>AI URL</dt>
										<dd>{profile.ai_url}</dd>
										<dt>API key</dt>
										<dd>{profile.has_key ? "set" : "not set"}</dd>
										<dt>LLM timeout</dt>
										<dd>{profile.llm_timeout}s</dd>
									</dl>
									<div className={styles["profile-actions"]}>
										<button type="button" onClick={() => handleEdit(profile)}>
											Edit
										</button>
										<button
											type="button"
											onClick={() => handleActivate(profile.id)}
											disabled={profile.is_active || busy}
										>
											Activate
										</button>
										<button
											type="button"
											onClick={() => setPendingDeleteId(profile.id)}
											disabled={busy}
										>
											Delete
										</button>
									</div>
									{pendingDeleteId === profile.id ? (
										<div className={styles["profile-delete-confirm"]}>
											<p>Delete profile “{profile.name}”?</p>
											<button
												ref={confirmDeleteRef}
												type="button"
												className={styles["profile-delete"]}
												onClick={() => handleDelete(profile.id)}
												disabled={busy}
											>
												Confirm delete
											</button>
											<button type="button" onClick={() => setPendingDeleteId(null)}>
												Cancel
											</button>
										</div>
									) : null}
								</li>
							))}
						</ul>
					)}
				</>
			)}
			{form === null ? null : (
				<form className={styles["profile-form"]} onSubmit={handleSubmit}>
					<h2 className={styles["profile-form-title"]}>
						{form.profileId === null ? "Add profile" : "Edit profile"}
					</h2>
					{PROFILE_FIELDS.map((spec) => {
						const inputId = `profile-${spec.field}`;
						const value = form.values[spec.field];
						const handleChange = (
							event: ChangeEvent<HTMLInputElement | HTMLSelectElement>,
						) => {
							handleFieldChange(spec.field, event.currentTarget.value);
						};
						return (
							<div key={spec.field} className={styles["profile-field"]}>
								<label htmlFor={inputId}>{spec.label}</label>
								{spec.options === undefined ? (
									<input
										id={inputId}
										type={spec.type ?? "text"}
										step={spec.type === "number" ? "any" : undefined}
										min={spec.type === "number" ? "0" : undefined}
										autoComplete={spec.type === "password" ? "off" : undefined}
										placeholder={
											spec.field === "ai_key" && form.profileId !== null
												? KEEP_KEY_HINT
												: undefined
										}
										value={value}
										onChange={handleChange}
									/>
								) : (
									<select id={inputId} value={value} onChange={handleChange}>
										{spec.options.map((option) => (
											<option key={option} value={option}>
												{option}
											</option>
										))}
									</select>
								)}
							</div>
						);
					})}
					<div className={styles["profile-form-actions"]}>
						<button type="submit" disabled={busy}>
							Save
						</button>
						<button type="button" onClick={() => setForm(null)}>
							Cancel
						</button>
					</div>
				</form>
			)}
		</main>
	);
}
