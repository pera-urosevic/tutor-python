import { useRef, useState, type ChangeEvent, type FormEvent } from "react";
import type { StoryStateResponse } from "../api";

interface StoryHeaderProps {
	storyState: StoryStateResponse;
	buttonsDisabled: boolean;
	onNewStory: (topic: string) => void;
	onUploadStory: (file: File) => void;
	onSelectStory: (storyId: number) => void;
	onRemoveStory: (storyId: number) => void;
}

export default function StoryHeader({
	storyState,
	buttonsDisabled,
	onNewStory,
	onUploadStory,
	onSelectStory,
	onRemoveStory,
}: StoryHeaderProps) {
	const [topic, setTopic] = useState("");
	const fileInputRef = useRef<HTMLInputElement>(null);

	const targetLang = storyState.story?.target_lang ?? storyState.target_lang;
	const nativeLang = storyState.story?.native_lang ?? storyState.native_lang;

	const handleNewStorySubmit = (event: FormEvent<HTMLFormElement>) => {
		event.preventDefault();
		onNewStory(topic);
	};

	const handleUploadSubmit = (event: FormEvent<HTMLFormElement>) => {
		event.preventDefault();
		const file = fileInputRef.current?.files?.[0] ?? null;
		if (file !== null) {
			onUploadStory(file);
		}
	};

	const handleSelectChange = (event: ChangeEvent<HTMLSelectElement>) => {
		if (event.currentTarget.value === "") {
			return;
		}
		onSelectStory(Number(event.currentTarget.value));
	};

	const handleRemove = () => {
		const storyId = storyState.selected_story_id;
		if (storyId === null) {
			return;
		}
		if (!window.confirm("Remove this story?")) {
			return;
		}
		onRemoveStory(storyId);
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
				{storyState.stories.length > 0 ? (
					<div id="story-picker" className="story-picker">
						<select
							name="story_id"
							className="story-select"
							aria-label="Saved stories"
							value={storyState.selected_story_id ?? ""}
							onChange={handleSelectChange}
						>
							{storyState.selected_story_id === null ? (
								<option value="" disabled>
									Select a story…
								</option>
							) : null}
							{storyState.stories.map((saved) => (
								<option key={saved.id} value={saved.id}>
									{saved.title} · {saved.created_at.slice(0, 16).replace("T", " ")}
								</option>
							))}
						</select>
						<button
							type="button"
							className="remove-story"
							disabled={buttonsDisabled || storyState.selected_story_id === null}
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
