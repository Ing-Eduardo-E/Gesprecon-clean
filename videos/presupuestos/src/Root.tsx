import { Composition } from "remotion";
import {
  PresupuestosVideo,
  VIDEO_FPS,
  VIDEO_DURATION_FRAMES,
  DEFAULT_SCENE_DURATIONS,
  calculateMetadata,
  VideoProps,
} from "./PresupuestosVideo";

export const RemotionRoot = () => {
  return (
    <Composition
      id="PresupuestosVideo"
      component={PresupuestosVideo}
      durationInFrames={VIDEO_DURATION_FRAMES}
      fps={VIDEO_FPS}
      width={1280}
      height={720}
      defaultProps={{ sceneDurations: DEFAULT_SCENE_DURATIONS, audioSrcs: {} } satisfies VideoProps}
      calculateMetadata={calculateMetadata}
    />
  );
};
