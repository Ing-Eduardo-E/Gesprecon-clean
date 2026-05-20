import { Composition } from "remotion";
import {
  VigenciasFuturasVideo,
  VIDEO_FPS,
  VIDEO_DURATION_FRAMES,
  DEFAULT_SCENE_DURATIONS,
  calculateMetadata,
  VideoProps,
} from "./VigenciasFuturasVideo";

export const RemotionRoot = () => {
  return (
    <Composition
      id="VigenciasFuturasVideo"
      component={VigenciasFuturasVideo}
      durationInFrames={VIDEO_DURATION_FRAMES}
      fps={VIDEO_FPS}
      width={1280}
      height={720}
      defaultProps={{ sceneDurations: DEFAULT_SCENE_DURATIONS, audioSrcs: {} } satisfies VideoProps}
      calculateMetadata={calculateMetadata}
    />
  );
};
