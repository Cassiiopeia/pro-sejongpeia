// dist 안의 HTML 파일 경로 > 공개 주소 경로 (Windows 의 '\' 도 '/' 로, #174)
import path from 'node:path';

export function toPageUrlPath(basePath, distDirectory, htmlFile, pathModule = path) {
  const relativeSegments = pathModule.relative(distDirectory, htmlFile).split(pathModule.sep);
  return `${basePath}/${relativeSegments.join('/').replace(/index\.html$/, '')}`;
}
