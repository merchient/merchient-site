// R7: /watch/ plays itself. The site's own file: no network, nothing stored, no cookie.
// ?frame=1 shows the six steps alone in a 16 by 9 frame (for recording); otherwise a "Play again" button.
(function () {
  var frame = new URLSearchParams(window.location.search).get('frame') === '1';
  if (frame) document.documentElement.classList.add('frame');
  document.addEventListener('DOMContentLoaded', function () {
    var play = document.querySelector('.play');
    if (!play || frame) return;
    var again = document.createElement('button');
    again.type = 'button';
    again.className = 'play-again';
    again.textContent = 'Play again';
    again.addEventListener('click', function () {
      play.getAnimations({ subtree: true }).forEach(function (a) { a.cancel(); a.play(); });
    });
    play.appendChild(again);
  });
})();
