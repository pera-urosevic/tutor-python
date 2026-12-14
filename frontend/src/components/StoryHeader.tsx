import { useRef, useState, type ChangeEvent, type FormEvent } from "react";
import type { StorySummaryResponse } from "../api";

interface StoryHeaderProps {
	targetLang: string;
	nativeLang: string;
	stories: StorySummaryResponse[];
	selectedStoryId: number | null;
	buttonsDisabled: boolean;
	onNewStory: (topic: string) => void;
	onUploadStory: (file: File) => void;
	onSelectStory: (storyId: number) => void;
	onRemoveStory: (storyId: number) => void;
}

const storyDateFormatter = new Intl.DateTimeFormat("en", {
	year: "numeric",
	month: "short",
	day: "numeric",
	hour: "numeric",
	minute: "2-digit",
	timeZone: "UTC",
});

export function formatStoryDate(createdAt: string): string {
	// The API stores UTC timestamps; some arrive without an explicit offset.
	const hasTimeZone = /(?:[zZ]|[+-]\d{2}:?\d{2})$/.test(createdAt);
	const date = new Date(hasTimeZone ? createdAt : `${createdAt}Z`);
	return storyDateFormatter.format(date);
}

export default function StoryHeader({
	targetLang,
	nativeLang,
	stories,
	selectedStoryId,
	buttonsDisabled,
	onNewStory,
	onUploadStory,
	onSelectStory,
	onRemoveStory,
}: StoryHeaderProps) {
	const [topic, setTopic] = useState("");
	const fileInputRef = useRef<HTMLInputElement>(null);

	const handleNewStorySubmit = (event: FormEvent<HTMLFormElement>) => {
		event.preventDefault();
		onNewStory(topic);
		setTopic("");
	};

	const handleUploadSubmit = (event: FormEvent<HTMLFormElement>) => {
		event.preventDefault();
		const file = fileInputRef.current?.files?.[0] ?? null;
		if (file !== null) {
			onUploadStory(file);
		}
		if (fileInputRef.current !== null) {
			fileInputRef.current.value = "";
		}
	};

	const handleSelectChange = (event: ChangeEvent<HTMLSelectElement>) => {
		if (event.currentTarget.value === "") {
			return;
		}
		onSelectStory(Number(event.currentTarget.value));
	};

	const handleRemove = () => {
		if (selectedStoryId === null) {
			return;
		}
		if (!window.confirm("Remove this story?")) {
			return;
		}
		onRemoveStory(selectedStoryId);
	};

	return (
		<header className="masthead">
			<p className="tagline">Read a story in your target language, one word at a time.</p>
			<p className="languages">{targetLang} ⇒ {nativeLang}</p>
			<div className="story-actions">
				<form className="upload-story-form" onSubmit={handleUploadSubmit}>
					<input
						type="file"
						id="story-file"
						name="story_file"
						className="story-file"
						accept=".txt,text/plain"
						ref={fileInputRef}
					/>
					<button type="submit" className="upload-story" disabled={buttonsDisabled}>
						Upload story
					</button>
				</form>
				<form className="new-story-form" onSubmit={handleNewStorySubmit}>
					<input
						type="text"
						id="story-topic"
						name="topic"
						className="story-topic"
						placeholder="Describe a topic…"
						autoComplete="off"
						value={topic}
						onChange={(event) => {
							setTopic(event.target.value);
						}}
					/>
					<button type="submit" className="new-story" disabled={buttonsDisabled}>
						New story
					</button>
				</form>
				{stories.length > 0 ? (
					<div id="story-picker" className="story-picker">
						<select
							name="story_id"
							className="story-select"
							aria-label="Saved stories"
							value={selectedStoryId ?? ""}
							onChange={handleSelectChange}
						>
							{selectedStoryId === null ? (
								<option value="" disabled>
									Select a story…
								</option>
							) : null}
							{stories.map((saved) => (
								<option key={saved.id} value={saved.id}>
									{saved.title} · {formatStoryDate(saved.created_at)}
								</option>
							))}
						</select>
						<button
							type="button"
							className="remove-story"
							disabled={buttonsDisabled || selectedStoryId === null}
							onClick={handleRemove}
						>
							Remove
						</button>
					</div>
				) : null}
			</div>
		</header>
	);
}
